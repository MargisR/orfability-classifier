"""Compare v3 descriptors, pipeline scaling and individual held-out calls to training exports."""
from pathlib import Path
import sys,json,gc
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
import engine as e
import pandas as pd
import numpy as np
from importlib.metadata import version
root=Path(sys.argv[1])
ref=json.loads(Path(__file__).with_name('reference.json').read_text())
for sp,info in e.CONFIG.items():
    if info['sklearn']!=version('scikit-learn'):continue
    folder=next(d for d in root.glob(('Dme' if sp=='Dmel' else sp)+'*') if d.is_dir())
    def table(name):
        return pd.read_csv(folder/(name+'.csv'),nrows=500)
    raw=table('FTable56_raw')
    transformed=table('FTable56_transformed')
    hold=table('OOF_and_test_predictions')
    hold=hold[hold.split=='test'].head(30)
    assert len(hold)>0
    x=pd.DataFrame(map(e.extract_features,raw.sequence))
    assert list(x.columns)==list(raw.columns[-56:])==list(transformed.columns[-56:])
    np.testing.assert_allclose(x,raw[e.COLUMNS],atol=1e-10,rtol=1e-9)
    models=e.bundle(sp)
    pre=models['LogisticRegression']['pipeline'].named_steps['features']
    np.testing.assert_allclose(pre.transform(x),transformed[e.COLUMNS],atol=1e-9,rtol=1e-8)
    test=pd.DataFrame(map(e.extract_features,hold.sequence))
    for name,saved in models.items():
        pred=np.asarray(saved['pipeline'].predict(test)).ravel()
        np.testing.assert_array_equal(pred,hold[name].to_numpy(),err_msg=sp+name)
    check=pd.DataFrame(map(e.extract_features,ref['peptides']))
    counts=e.votes(models,check)
    assert counts[0]==e.votes(models,check.iloc[:1])[0]
    print(sp,len(x),len(hold),counts.tolist(),flush=True)
    del saved,models,pre
    gc.collect()
