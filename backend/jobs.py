"""Background classification jobs: the whole input is normalized as one table.

The page uploads the input in small chunks. Each chunk's descriptors are computed on
arrival and kept as compact float64 arrays, together with the running column min/max.
Running the job applies one Min-Max table to everything, then loads each species'
models once and predicts block by block. No HTTP request lasts more than one chunk,
so long analyses never hit a request timeout.

The arithmetic matches engine.classify on the same input: identical results, but
memory grows with the number of unique sequences only (about 0.5 KB each).
"""
import gc
import hashlib
import os
import threading
import time
from array import array

import numpy as np
import pandas as pd

import engine

MAX_UNIQUE = int(os.getenv('ORF_MAX_UNIQUE', '1000000'))
CHUNK_LIMIT = 20000          # sequences per upload request
BLOCK = 100000               # rows per predict call
IDLE = 300                   # seconds before an abandoned upload can be replaced


class JobError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class Job:
    def __init__(self, job_id):
        self.id = job_id
        self.state = 'uploading'        # uploading -> running -> done | error
        self.keys = {}                  # sequence digest -> unique row
        self.order = array('i')         # submitted position -> unique row
        self.chunks = []                # float64 descriptor arrays of new unique rows
        self.columns = None
        self.lo = self.hi = None
        self.next = 0                   # next expected chunk index (makes retries idempotent)
        self.done = 0                   # species finished
        self.votes = {}
        self.error = None
        self.touched = time.time()
        self.lock = threading.Lock()    # serializes uploads, so a retry waits for the original

    def status(self):
        out = {'id': self.id, 'state': self.state, 'received': len(self.order),
               'unique': len(self.keys) if self.keys is not None else None,
               'species_done': self.done, 'species_total': len(engine.CONFIG)}
        if self.error:
            out['error'] = self.error
        return out


_lock = threading.Lock()   # guards CURRENT
CURRENT = None


def create(job_id):
    """Start a job; repeating the same id returns the existing job, so retries are safe."""
    global CURRENT
    if not job_id or len(job_id) > 64 or not job_id.replace('-', '').isalnum():
        raise JobError(400, 'Invalid job id.')
    with _lock:
        job = CURRENT
        if job and job.id == job_id:
            job.touched = time.time()
            return job
        if job and (job.state == 'running' or (job.state == 'uploading' and time.time() - job.touched < IDLE)):
            raise JobError(409, 'The server is busy with another analysis. Try again later.')
        CURRENT = Job(job_id)
        gc.collect()
        return CURRENT


def get(job_id):
    job = CURRENT
    if not job or job.id != job_id:
        raise JobError(404, 'Analysis not found. The server may have restarted. Retry the analysis.')
    job.touched = time.time()
    return job


def add(job, index, peps, compute_lock):
    """Append one chunk of sequences. A repeated index (a retry) is acknowledged without re-adding."""
    with job.lock:
        _add(job, index, peps, compute_lock)


def _add(job, index, peps, compute_lock):
    if job.state != 'uploading':
        raise JobError(409, 'This analysis is no longer accepting sequences.')
    if index == job.next - 1:
        return
    if index != job.next:
        raise JobError(409, 'Unexpected chunk order.')
    if not isinstance(peps, list) or not peps or len(peps) > CHUNK_LIMIT:
        raise JobError(400, 'Invalid chunk.')
    if any(not isinstance(p, str) or not p or set(p) - engine.VALID_AMINO_ACIDS for p in peps):
        raise JobError(400, 'Invalid peptides.')
    rows, new = [], []
    keys = job.keys
    pending = {}
    for p in peps:
        k = hashlib.blake2b(p.encode(), digest_size=16).digest()
        row = keys.get(k)
        if row is None:
            row = pending.get(k)
        if row is None:
            row = len(keys) + len(pending)
            pending[k] = row
            new.append(p)
        rows.append(row)
    if len(keys) + len(pending) > MAX_UNIQUE:
        raise JobError(413, f'The input exceeds the server limit of {MAX_UNIQUE:,} unique sequences.')
    if new:
        if not compute_lock.acquire(False):
            raise JobError(503, 'Server busy.')
        try:
            arr, cols = engine.features(new)
        finally:
            compute_lock.release()
        if job.columns is None:
            job.columns = cols
        elif cols != job.columns:
            raise JobError(500, 'Inconsistent descriptors.')
        lo, hi = arr.min(axis=0), arr.max(axis=0)
        job.lo = lo if job.lo is None else np.minimum(job.lo, lo)
        job.hi = hi if job.hi is None else np.maximum(job.hi, hi)
        job.chunks.append(arr)
    keys.update(pending)
    job.order.extend(rows)
    job.next += 1


def start(job, compute_lock):
    """Begin classification in the background. Repeated calls are harmless."""
    with job.lock:
        if job.state != 'uploading':
            return
        _start(job, compute_lock)


def _start(job, compute_lock):
    if not job.order:
        raise JobError(400, 'No sequences uploaded.')
    job.state = 'running'
    job.keys = None          # only needed while uploading
    threading.Thread(target=_run, args=(job, compute_lock), daemon=True).start()


def _blocks(job):
    """Concatenate the uploaded chunks into blocks of about BLOCK rows, as DataFrames."""
    group, size = [], 0
    for arr in job.chunks:
        group.append(arr)
        size += len(arr)
        if size >= BLOCK:
            yield pd.DataFrame(np.concatenate(group), columns=job.columns)
            group, size = [], 0
    if group:
        yield pd.DataFrame(np.concatenate(group), columns=job.columns)


def _run(job, compute_lock):
    with compute_lock:
        try:
            # One Min-Max table for the whole input, same formula as engine.normalize_table.
            span = job.hi - job.lo
            span = np.where(span != 0, span, 1.0)
            for arr in job.chunks:
                np.subtract(arr, job.lo, out=arr)
                np.divide(arr, span, out=arr)
            order = np.frombuffer(job.order, dtype=np.int32)
            for sp in engine.CONFIG:
                print('job', job.id[:8], sp, flush=True)
                models = engine.bundle(sp)
                unique = np.concatenate([engine.votes(models, x) for x in _blocks(job)]).astype(np.int8)
                job.votes[sp] = unique[order]
                del models, unique
                gc.collect()
                job.done += 1
            job.state = 'done'
        except Exception as exc:
            print('job', job.id[:8], type(exc).__name__, exc, flush=True)
            job.error = 'Classification failed. Retry the analysis.'
            job.state = 'error'
        finally:
            job.chunks = None
            gc.collect()


def page(job, start, end):
    if job.state != 'done':
        raise JobError(409, 'Results are not ready.')
    n = len(job.order)
    if not 0 <= start < end <= n or end - start > 250000:
        raise JobError(400, 'Invalid range.')
    out = {sp: v[start:end].tolist() for sp, v in job.votes.items()}
    out['normalization'] = 'input-minmax-v1'
    return out
