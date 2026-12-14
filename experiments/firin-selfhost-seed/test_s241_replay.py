"""S241 refill: only failed S240 Clang lane and two independent new cached lanes."""
import replay_s229
from replay_s241_gfni import run_gfni
from replay_s241_cached import run_cached
from test_s229_replay import main
def lane(name,compiler,t,pows,oracle):
 if name=="repair":run_gfni(compiler,t,pows,oracle)
 elif name=="cached":run_cached(compiler,t,pows,oracle)
 else:raise AssertionError(name)
if __name__=="__main__":
 replay_s229.run_lane=lane
 main()
