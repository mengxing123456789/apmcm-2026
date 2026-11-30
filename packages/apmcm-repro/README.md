# apmcm-2026-repro container

A small checker/LaTeX image for this repository. It is **not** a GPU training
image: `torch` and CUDA are intentionally absent (host training is documented
in `solutions/A/REPRODUCIBILITY.md`).

## Build

```bash
docker build -f packages/apmcm-2026-repro/Dockerfile -t apmcm-2026-repro:2026 .
```

## Run the frozen-artifact check

```bash
docker run --rm -v "$PWD:/work" -w /work/solutions/A apmcm-2026-repro:2026 \
  python check_reproduction.py
```

Expected: `tables 17/17 identical`, `numbers 118/118 claims consistent`.

## Compile the paper

```bash
docker run --rm -v "$PWD:/work" -w /work/solutions/A/paper apmcm-2026-repro:2026 \
  sh -c 'xelatex -interaction=nonstopmode main.tex && xelatex -interaction=nonstopmode main.tex'
```

## Publish to GHCR

```bash
echo "$GH_TOKEN" | docker login ghcr.io -u <user> --password-stdin
docker tag apmcm-2026-repro:2026 ghcr.io/<user>/apmcm-2026-repro:2026
docker push ghcr.io/<user>/apmcm-2026-repro:2026
```

`GH_TOKEN` needs `write:packages`. The repository also has
`.github/workflows/container.yml`, which builds and pushes this image with the
workflow `GITHUB_TOKEN` on every push to `main` (no local token needed).
