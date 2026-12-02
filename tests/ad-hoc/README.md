# Ad-hoc tests

On-device scripts for things the unit tests (`tests/lib/`) can't check: the
parser on real MicroPython, its import cost and heap use on a small board.
Each script's header says how to run it and how to read its output.

Copy `src/lib/mpyaml/` to the board's `/lib/mpyaml` first (`mpremote cp -r
src/lib/mpyaml :lib/`), then run a script with `mpremote run
tests/ad-hoc/<script>.py`.

## Scripts

None yet.
