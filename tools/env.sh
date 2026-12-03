# source me: shared state dir for dbhd / recorder / dbh
export DBH_STATE="${DBH_STATE:-$HOME/.cache/dbh}"
mkdir -p "$DBH_STATE"
export PATH="$(cd "$(dirname "${BASH_SOURCE[0]:-${(%):-%x}}")" && pwd):$PATH"
