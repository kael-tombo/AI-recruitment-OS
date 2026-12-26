#!/usr/bin/env bash
# The checks of .github/workflows/ci.yml on this computer, in a throwaway container
# made from the local runner image. Tests the last commit, not unsaved changes.
#
#   scripts/ci-local.sh [backend|frontend|e2e|all]
#
# It does NOT register a GitHub runner. This repository is public: a registered
# runner here could be made to run a stranger's pull request (docs/adr/0016).
# The container gets no token, no Docker socket and no folder of this computer.
set -euo pipefail
export MSYS_NO_PATHCONV=1
part=${1:-all}
image=${CI_IMAGE:-cb-ci-runner:1}
[[ $part =~ ^(backend|frontend|e2e|all)$ ]] || { echo "Unknown part: $part"; exit 2; }
docker image inspect "$image" >/dev/null 2>&1 || { echo "BLOCKED: the image $image is not on this computer."; exit 2; }
cd "$(git rev-parse --show-toplevel)"

clean() { docker rm -fv airos-ci airos-ci-redis airos-ci-db >/dev/null 2>&1 || true; }
trap clean EXIT
clean
# All three share one network, so services answer on localhost as they do on GitHub.
docker run -d --name airos-ci-db --memory 400m -e POSTGRES_DB=airos_test -e POSTGRES_USER=airos -e POSTGRES_PASSWORD=test "${CI_POSTGRES:-pgvector/pgvector:pg17}" >/dev/null
docker run -d --name airos-ci-redis --memory 100m --network container:airos-ci-db redis:7-alpine >/dev/null
docker run -d --name airos-ci --init --memory 2300m --memory-swap 3300m --cpus 4 --network container:airos-ci-db \
  -v airos-ci-cache:/cache --entrypoint sleep "$image" infinity >/dev/null
docker exec -u root airos-ci sh -c 'mkdir -p /src && chown node /src /cache'
git -c core.autocrlf=false archive --format=tar HEAD | docker exec -i airos-ci tar -x -C /src
echo "Testing $(git log -1 --format='%h %s')"

# Copied in first: read from a pipe, a step that reads its input would swallow the rest.
docker exec -i airos-ci sh -c 'cat > /tmp/checks.sh' <<'INSIDE'
export UV_CACHE_DIR=/cache/uv UV_PYTHON_INSTALL_DIR=/cache/python UV_LINK_MODE=copy npm_config_cache=/cache/npm PLAYWRIGHT_BROWSERS_PATH=/cache/browsers PATH="/cache/bin:$PATH"
export DATABASE_URL=postgresql+asyncpg://airos:test@localhost:5432/airos_test REDIS_URL=redis://localhost:6379/0 ENVIRONMENT=test
export SECRET_KEY='ci-test-secret-key-min-32-chars-placeholder!!' ENCRYPTION_KEY=ci-test-encryption-key-32-chars-placeholder
export NEXT_PUBLIC_API_URL=http://localhost:8000 NEXT_PUBLIC_WS_URL=ws://localhost:8000 AUTH_LOGIN_RATE_LIMIT_PER_MIN=1000 CI=true
wants() { [ "$PART" = all ] || [[ " $* " == *" $PART "* ]]; }
step() { echo "== $1 ($(date +%T))"; }

if wants backend e2e; then
  step "Python 3.12 and dependencies"
  [ -x /cache/bin/uv ] || curl -LsSf --retry 5 https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/cache/bin UV_NO_MODIFY_PATH=1 sh >/dev/null
  cd /src/backend
  uv venv -q --python 3.12 /tmp/venv && . /tmp/venv/bin/activate
  uv pip install -q -r requirements.txt ruff==0.8.6
  step Migrations; python -m alembic upgrade head 2>&1 | tail -1
fi
if wants backend; then
  step Ruff; (cd /src && ruff check backend --select E9,F63,F7,F811,F82)
  step "Backend tests"; python -m pytest tests/ -q --tb=short -p no:warnings 2>&1 | tail -25
fi
if wants frontend e2e; then
  cd /src/frontend; step "npm ci"; npm ci --no-audit --no-fund --loglevel=error
fi
if wants frontend; then
  step Lint; npm run lint --silent >/tmp/lint.log 2>&1 || { grep -B3 Error /tmp/lint.log; exit 1; }
  step Types; npx tsc --noEmit
fi
if wants frontend e2e; then step Build; npm run build --silent >/tmp/build.log 2>&1 || { tail -40 /tmp/build.log; exit 1; }; fi
if wants e2e; then
  step "Browser tests"
  cd /src/backend; python scripts/seed_browser_tests.py ../frontend/tests/.workspaces.json 2>&1 | tail -1
  (python -m uvicorn main:app --port 8000 >/tmp/api.log 2>&1 &)
  curl --retry 60 --retry-delay 1 --retry-all-errors -fsS http://localhost:8000/health >/dev/null
  cd /src/frontend; npx playwright install --with-deps chromium >/tmp/browser.log 2>&1 || { tail -20 /tmp/browser.log; exit 1; }
  npx playwright test --reporter=line 2>&1 | tail -30
fi
echo "ALL CHECKS PASSED: $PART"
INSIDE
docker exec -e PART="$part" airos-ci bash -euo pipefail /tmp/checks.sh </dev/null
