"""Reuse pinned S229 bootstrap for independent S236 lanes."""
import replay_s229
from replay_s236 import run_lane
from test_s229_replay import main
if __name__=="__main__":
 replay_s229.run_lane=run_lane
 main()
