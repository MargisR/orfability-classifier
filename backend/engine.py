import io
import math
import json
import zipfile
import statistics

from itertools import groupby
from pathlib import Path
from collections import Counter

import pandas as pd
import Bio

from Bio import SeqIO
from Bio.SeqUtils.ProtParam import ProteinAnalysis
from Bio.SeqUtils import ProtParamData

AMINO_ACIDS = "ACDEFGHIKLMNPQRSTVWY"
VALID_AMINO_ACIDS = set(AMINO_ACIDS)

# The first four groups partition the 20 standard amino acids.
# Other groups may overlap.
GROUPS = {
    "basic": "KRH",
    "acidic": "DE",
    "polar_uncharged": "STNQCY",
    "nonpolar": "AVLIMFWGP",
    "aromatic": "FWY",
    "strongly_basic": "KR",
    "DEKR": "DEKR",
    "aliphatic": "AILV",
    "sulfur": "CM",
    "hydroxyl": "STY",
    "amide": "NQ",
    "small": "ACDGNPST",
    "very_small": "AGS",
    "hydrophobic": "AVILMFWY",
}




# ============================================================
# RESIDUE SCALES
#
# Values follow AMINO_ACIDS order:
# ACDEFGHIKLMNPQRSTVWY
# ============================================================

# Eisenberg normalized consensus hydrophobicity.
EISENBERG = dict(zip(
    AMINO_ACIDS,
    [
        0.62, 0.29, -0.90, -0.74, 1.19,
        0.48, -0.40, 1.38, -1.50, 1.06,
        0.64, -0.78, 0.12, -0.85, -2.53,
        -0.18, -0.05, 1.08, 0.81, 0.26,
    ],
))

# Grantham polarity, relative scale units.
POLARITY = dict(zip(
    AMINO_ACIDS,
    [
        8.1, 5.5, 13.0, 12.3, 5.2,
        9.0, 10.4, 5.2, 11.3, 4.9,
        5.7, 11.6, 8.0, 10.5, 10.5,
        9.2, 8.6, 5.9, 5.4, 6.2,
    ],
))

# Charton-Charton polarizability, relative scale units.
POLARIZABILITY = dict(zip(
    AMINO_ACIDS,
    [
        0.046, 0.128, 0.105, 0.151, 0.290,
        0.000, 0.230, 0.186, 0.219, 0.186,
        0.221, 0.134, 0.131, 0.180, 0.291,
        0.062, 0.108, 0.140, 0.409, 0.298,
    ],
))

# Zamyatnin residue-volume scale, cubic angstroms.
VOLUME = dict(zip(
    AMINO_ACIDS,
    [
        88.6, 108.5, 111.1, 138.4, 189.9,
        60.1, 153.2, 166.7, 168.6, 166.7,
        162.9, 114.1, 112.7, 143.8, 173.4,
        89.0, 116.1, 140.0, 227.8, 193.6,
    ],
))

for scale_name, scale in [
    ("Eisenberg", EISENBERG),
    ("Grantham polarity", POLARITY),
    ("Charton-Charton polarizability", POLARIZABILITY),
    ("Zamyatnin volume", VOLUME),
    ("Kyte-Doolittle", ProtParamData.kd),
]:
    if not VALID_AMINO_ACIDS.issubset(scale):
        raise ValueError(
            f"Missing amino-acid values in scale: {scale_name}"
        )


# ============================================================
def extract_features(sequence):
    """Compute raw descriptors in the training column order."""
    counts = Counter(sequence)
    length = len(sequence)

    if length == 0:
        raise ValueError(
            "Cannot calculate features for an empty sequence."
        )

    if set(sequence) - VALID_AMINO_ACIDS:
        raise ValueError(
            "Feature extraction requires standard amino acids."
        )

    analysis = ProteinAnalysis(sequence)
    features = {}

    for aa in AMINO_ACIDS:
        features[f"freq_{aa}"] = counts[aa] / length

    for group_name, residues in GROUPS.items():
        features[f"freq_{group_name}"] = (
            sum(counts[aa] for aa in residues) / length
        )

    # Search pH 0-14 instead of the narrower default interval.
    lower_pH = 0.0
    upper_pH = 14.0

    for _ in range(80):
        middle_pH = (lower_pH + upper_pH) / 2

        if analysis.charge_at_pH(middle_pH) > 0:
            lower_pH = middle_pH
        else:
            upper_pH = middle_pH

    theoretical_pI = (lower_pH + upper_pH) / 2

    hydropathy_values = [
        ProtParamData.kd[aa]
        for aa in sequence
    ]

    volume_values = [
        VOLUME[aa]
        for aa in sequence
    ]

    entropy = -sum(
        (count / length) * math.log2(count / length)
        for count in counts.values()
    )

    longest_run = max(
        sum(1 for _ in run)
        for _, run in groupby(sequence)
    )

    features.update({
        "aa_types_present": len(counts),

        "isoelectric_point": theoretical_pI,

        "net_charge_pH4_0": analysis.charge_at_pH(4.0),

        "net_charge_pH7_4": analysis.charge_at_pH(7.4),

        "net_charge_pH10_0": analysis.charge_at_pH(10.0),

        "charge_per_residue_pH7_0": (
            analysis.charge_at_pH(7.0) / length
        ),

        "charge_per_residue_pH7_4": (
            analysis.charge_at_pH(7.4) / length
        ),

        "basic_acidic_fraction_difference": (
            counts["K"]
            + counts["R"]
            - counts["D"]
            - counts["E"]
        ) / length,

        "gravy_kyte_doolittle": (
            statistics.mean(hydropathy_values)
        ),

        "hydrophobicity_eisenberg_mean": (
            statistics.mean(
                EISENBERG[aa]
                for aa in sequence
            )
        ),

        "hydropathy_std": (
            statistics.pstdev(hydropathy_values)
        ),

        "hydropathy_min": min(hydropathy_values),

        "hydropathy_max": max(hydropathy_values),

        "hydropathy_range": (
            max(hydropathy_values) - min(hydropathy_values)
        ),

        "polarity_grantham_mean": (
            statistics.mean(
                POLARITY[aa]
                for aa in sequence
            )
        ),

        "polarizability_charton_mean": (
            statistics.mean(
                POLARIZABILITY[aa]
                for aa in sequence
            )
        ),

        "residue_volume_mean_A3": (
            statistics.mean(volume_values)
        ),

        "residue_volume_std_A3": (
            statistics.pstdev(volume_values)
        ),

        "aliphatic_index": (
            100 * (
                counts["A"]
                + 2.9 * counts["V"]
                + 3.9 * (counts["I"] + counts["L"])
            ) / length
        ),

        "extinction_280_reduced_Minv_cminv": (
            5500 * counts["W"]
            + 1490 * counts["Y"]
        ),

        "shannon_entropy_bits": entropy,

        "longest_homopolymer_fraction": (
            longest_run / length
        ),
    })

    return features

import hashlib, pickle, gc, gzip, subprocess, sys

from importlib.metadata import version
import numpy as np
ROOT=Path(__file__).resolve().parent
import os
LOCAL_WEIGHTS=ROOT/'weights-local'
DEFAULT_MODELS=LOCAL_WEIGHTS if (LOCAL_WEIGHTS/'config.json').is_file() else ROOT/'weights'
MODELS=Path(os.environ.get('ORF_MODELS',DEFAULT_MODELS))
DEFAULT_CONFIG=(LOCAL_WEIGHTS if MODELS.resolve()==LOCAL_WEIGHTS else ROOT)/'config.json'
CONFIG_PATH=Path(os.environ.get('ORF_CONFIG',DEFAULT_CONFIG))
CONFIG=json.loads(CONFIG_PATH.read_text(encoding='utf-8-sig'))

import xgboost as xgb
class PortableBooster(xgb.Booster):
    def __setstate__(self,state):
        try:
            super().__setstate__(state)
        except xgb.core.XGBoostError as exc:
            if 'input stream corrupted' not in str(exc):raise
            data=state['handle']
            marker=b'L'+(5).to_bytes(8,'big')+b'Model'
            if data.count(marker)!=1 or not data.endswith(b'}}'):raise
            model=data.split(marker,1)[1][:-1]
            self.__init__()
            self.load_model(bytearray(model))
            self.__dict__.update({k:v for k,v in state.items() if k!='handle'})
            if self.num_features()!=56 or not self.num_boosted_rounds():raise

class BundleReader(pickle.Unpickler):
    def find_class(self,module,name):
        if (module,name)==('xgboost.core','Booster'):return PortableBooster
        return super().find_class(module,name)


VERSION = "orfability-56-v3"
COLUMNS = list(extract_features("ACDEFGHI"))
if len(COLUMNS) != 56:
    raise RuntimeError("Expected 56 descriptors")


def bundle(sp):
    """Read the original training pipelines, verifying the archive before unpickling."""
    info = CONFIG[sp]
    if version('scikit-learn') != info['sklearn']:
        raise RuntimeError('Incorrect scikit-learn runtime for '+sp)
    path = MODELS / info['name']
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest().upper()!=info['sha']:
            raise ValueError('File changed: '+path.name)
        f.seek(0)
        if path.suffix=='.zip':
            with zipfile.ZipFile(f) as archive:
                parts={}
                for name in archive.namelist():
                    with archive.open(name) as part:
                        parts[Path(name).stem]=BundleReader(part).load()
        else:
            with gzip.GzipFile(fileobj=f) as stream:
                parts=BundleReader(stream).load()
    models={}
    for name,part in parts.items():
        if (part['version']!=VERSION or list(part['features'])!=COLUMNS
                or part['versions']['scikit-learn']!=info['sklearn']
                or set(part['models'])!={name}):
            raise ValueError('Invalid model schema: '+sp+'/'+name)
        saved=part['models'][name]
        if list(saved['features'])!=COLUMNS:
            raise ValueError('Invalid model columns: '+sp+'/'+name)
        models[name]=saved
    if len(models)!=11:
        raise ValueError('Expected 11 models')
    return models


def votes(models,x):
    """Pass raw columns once. Each saved pipeline owns its fitted preprocessing."""
    if list(x.columns)!=COLUMNS or not np.isfinite(x.to_numpy()).all():
        raise ValueError('Expected 56 ordered finite descriptors')
    total=np.zeros(len(x),dtype=np.int8)
    for saved in models.values():
        pred=np.asarray(saved['pipeline'].predict(x)).reshape(-1)
        if len(pred)!=len(x) or not np.isin(pred,[0,1]).all():
            raise ValueError('Invalid predictions')
        total+=pred.astype(np.int8)
    return total


def predict_blocks(sp,blocks):
    if version('scikit-learn')==CONFIG[sp]['sklearn']:
        models=bundle(sp)
        return np.concatenate([votes(models,x) for x in blocks])
    # Isolate the other sklearn/XGBoost pair. Only one block crosses the pipe at a time.
    env=os.environ.copy()
    local_runtime = Path(sys.prefix) / 'runtime56'
    default_runtime = local_runtime if local_runtime.is_dir() else MODELS/'runtime56'
    env['PYTHONPATH']=os.environ.get('ORF_RUNTIME_110',str(default_runtime))
    results=[]
    with subprocess.Popen([sys.executable,__file__,sp],env=env,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        try:
            for x in blocks:
                if list(x.columns)!=COLUMNS:
                    raise ValueError('Unexpected descriptor order')
                proc.stdin.write(len(x).to_bytes(8,'little'))
                proc.stdin.write(x.to_numpy(dtype='<f8').tobytes())
                proc.stdin.flush()
                response=proc.stdout.read(len(x))
                if len(response)!=len(x):
                    raise RuntimeError('Model worker stopped: '+sp)
                results.append(np.frombuffer(response,dtype=np.int8))
            proc.stdin.close()
            if proc.wait()!=0:
                raise RuntimeError('Model worker failed: '+sp)
        finally:
            if proc.poll() is None:
                proc.kill()
    return np.concatenate(results)


def features(peps):
    raw=pd.DataFrame(map(extract_features,peps))
    arr=raw.to_numpy(dtype=np.float64)
    if list(raw.columns)!=COLUMNS or not np.isfinite(arr).all():
        raise ValueError('Expected 56 ordered finite descriptors')
    return arr,COLUMNS.copy()


def classify(peps):
    if not isinstance(peps,list) or not peps or any(not isinstance(p,str) or not p or set(p)-VALID_AMINO_ACIDS for p in peps):
        raise ValueError('Invalid peptides')
    unique=list(dict.fromkeys(peps))
    x=pd.DataFrame(map(extract_features,unique))
    index={p:i for i,p in enumerate(unique)}
    result={}
    for sp in CONFIG:
        print(sp,flush=True)
        try:
            counts=predict_blocks(sp,[x]).tolist()
            result[sp]=[counts[index[p]] for p in peps]
        except Exception as exc:
            print(sp,type(exc).__name__,flush=True)
            result[sp]=None
        gc.collect()
    return result


if __name__=='__main__':
    import contextlib
    output=sys.stdout.buffer
    with contextlib.redirect_stdout(sys.stderr):
        models=bundle(sys.argv[1])
        while header:=sys.stdin.buffer.read(8):
            n=int.from_bytes(header,'little')
            block=sys.stdin.buffer.read(n*len(COLUMNS)*8)
            x=pd.DataFrame(np.frombuffer(block,dtype='<f8').reshape(n,len(COLUMNS)).copy(),columns=COLUMNS)
            output.write(votes(models,x).tobytes())
            output.flush()
