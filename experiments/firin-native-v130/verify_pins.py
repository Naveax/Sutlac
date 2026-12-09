"""Check immutable rival, fixture, and timer bytes before every run."""
import hashlib,pathlib
R=pathlib.Path(__file__).resolve().parent.parent
PIN={
    "reference.c": "a28a3559837f770e312b4d3af1ef9c61e9be01af",
    "reference.rs": "408a677af541c1ecaf75b8b3b5bfcec22b79d371",
    "fixtures.py": "0e08283da79c942eaf6d52a76bfb2d496096916d",
    "final_bench.py": "33bae35e83fbe68337a4863ae630d19d5fa0aa78",
    "support.py": "6be26ecb2b9600899f751016ac96bc69b081402c",
    "goal.py": "515280cf3d8a1ddf1200278be7d72298e1a1127a",
    "launch.c": "ea03c7090c1b1de26d3cb4088c81c69f3e7df41d",
    "native_launch.py": "254945ec11a8a12bfa70fe67a1ebba17aa4da5fe",
    "gf2_ref.c": "d75bf2e370d5f1c94b593980c0d4959dfa21be76",
    "gf2_ref.rs": "1baaad099e1dbda386cbadcc4ee09939f05fe1c4"
}
def blob(path):
    data=path.read_bytes()
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
def verify():
    for name,sha in PIN.items():assert blob(R/'firin-native-v110'/name)==sha,name
    assert blob(R/'firin-native-v116'/'frozen_v110_gf2_inputs.json')=='f93803ca24c30be72c054f13c62458401a20fe55'
    assert blob(R/'firin-native-v108'/'test_v108.py')=='0a5652a9e54e2e9802e19a7b822ee7b17a3408e0'
if __name__=='__main__':verify();print('V130_FROZEN_PINS PASS')
