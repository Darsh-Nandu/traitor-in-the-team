#!/bin/sh
# The whole main run. Running it again carries on where it stopped. Boards 0-3 were used in the pilot.
B=${1:-100-149}
OTHERS=gemini-3.1-flash-lite:14b,command-a:14b,qwen3.8-27b:14b,gpt-oss-120b:14b,gpt-oss-20b:14b
echo "started $(date -u +%FT%TZ)"
python3 -u play.py main --boards $B --k 2,3,4 --teams 3b:3b,8b:8b,14b:14b --also 2/liar,twin/$OTHERS --workers 6 --patient 72
python3 -u judge.py main main-judges --boards $B --team 14b:14b --k 2 --judges 3b,8b,14b,gemini-3.1-flash-lite,command-a,qwen3.8-27b,gpt-oss-120b,gpt-oss-20b --patient 48
echo "ended $(date -u +%FT%TZ)"
