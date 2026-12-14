"""S238 isolated exact-source lowering lane."""
import replay_s229
from replay_s238 import run_lane
from test_s229_replay import main
if __name__=="__main__":
 replay_s229.run_lane=run_lane
 main()
