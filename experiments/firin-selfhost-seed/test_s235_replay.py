"""Reuse exact S229 bootstrap without rerunning accepted S233/234 lanes."""
import replay_s229
from replay_s235 import run_lane
from test_s229_replay import main
if __name__=="__main__":
 replay_s229.run_lane=run_lane
 main()
