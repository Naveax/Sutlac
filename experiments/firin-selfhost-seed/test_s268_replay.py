import os,replay_s229
from replay_s268 import run_lane as repair
from replay_s268_bank import run_lane as bank
from test_s229_replay import main
if __name__=="__main__":
 replay_s229.run_lane=bank if os.environ["LANE"].startswith("bank-") else repair
 main()
