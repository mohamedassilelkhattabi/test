# Purdue SURF 2027 Portfolio — Mohamed Assil El Khattabi

Two zero-dependency Python 3 engineering projects built directly from Calculus & Linear Algebra fundamentals for Purdue SURF 2027 applications:

1. **`sme-cnc-watch/`** — Tailored to **`#Research00008` (AI Implementation for Small and Medium Size Manufacturing Companies)**.
2. **`tweezer-force-lab/`** — Tailored to **`#Research00041` (LPII: Measuring the Forces of Injectable Drug Particles with Optical Tweezers)**.

## Run All Tests & Regenerate Reports
```powershell
cd sme-cnc-watch
python monitor.py
python -m unittest -v test_monitor.py

cd ..\tweezer-force-lab
python tracker.py
python -m unittest -v test_tracker.py
```

## Publish to GitHub Pages (`mohamedassilelkhattabi.github.io`)
Clone your repo, copy these folders + `index.html` into it, commit, and push:
```bash
git clone https://github.com/mohamedassilelkhattabi/mohamedassilelkhattabi.github.io.git
# copy index.html, sme-cnc-watch/, and tweezer-force-lab/ into the cloned folder
git add .
git commit -m "Add Purdue SURF 2027 projects (#Research00008 and #Research00041)"
git push origin main
```
