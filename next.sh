#!/usr/bin/env bash
# Does the next run of the capture that is under way, and pushes what comes back. The same line every time: ./next.sh
set -euo pipefail
cd "$(dirname "$0")"
module=loquelic-pitch
if [ "$(git branch --show-current)" = main ]; then echo "This pushes raw recordings, and those stay off main. Switch to the module's own branch first."; exit 1; fi
git pull -q --ff-only || echo "Couldn't get the newest version. Carrying on with this one."
stopped=0; awake=(); command -v caffeinate >/dev/null && awake=(caffeinate -i)
${awake[@]+"${awake[@]}"} .venv/bin/python own_sound.py leave "$module" "$@" || stopped=$?
git add "results/$module"* "recordings/$module"
[ -d "recordings/$module-stopped" ] && git add "recordings/$module-stopped"
git diff --cached --quiet || git commit -qm "$module: another run"
git push -q && echo "Pushed." || echo "It's saved, but couldn't be pushed. The next run will push it too."
exit $stopped
