DATA_DIR?=data
DB_LOCAL?=$(DATA_DIR)/valmiki.db
REMOTE_HOST?=hetzner-first-machine
REMOTE_DIR?=/root/valmiki
REMOTE_DB?=/var/lib/valmiki/valmiki.db
SERVICE?=valmiki
REMOTE_UV?=/root/.local/bin/uv
SSH=ssh -T -o RemoteCommand=none
DEPLOY_SHA=$(shell git rev-parse --short HEAD)
DB_REMOTE=$(REMOTE_HOST):$(REMOTE_DB)

.PHONY: run test deploy logs db-check db-pull db-push install-service

run:
	VALMIKI_DATA_DIR=$(DATA_DIR) uv run valmiki serve

test:
	uv run --extra dev pytest -q
	uv run ruff check src/valmiki tests

deploy: test
	@test "$$(git branch --show-current)" = "main" || (echo "Deploy requires main"; exit 1)
	@git diff --quiet && git diff --cached --quiet || (echo "Deploy requires a clean commit"; exit 1)
	$(SSH) $(REMOTE_HOST) 'test "$$(git -C $(REMOTE_DIR) branch --show-current)" = "main" && git -C $(REMOTE_DIR) diff --quiet && git -C $(REMOTE_DIR) diff --cached --quiet'
	git push origin main
	$(SSH) $(REMOTE_HOST) 'set -eu; trap "systemctl start $(SERVICE)" EXIT; systemctl stop $(SERVICE); cp --preserve=mode,timestamps --no-clobber $(REMOTE_DB) $(REMOTE_DB).pre-$(DEPLOY_SHA); git -C $(REMOTE_DIR) pull --ff-only; $(REMOTE_UV) --directory $(REMOTE_DIR) sync --frozen; systemctl start $(SERVICE); trap - EXIT'
	@test "$$($(SSH) $(REMOTE_HOST) 'git -C $(REMOTE_DIR) rev-parse --short HEAD')" = "$(DEPLOY_SHA)"
	$(SSH) $(REMOTE_HOST) 'systemctl is-active $(SERVICE); curl --fail --silent --retry 15 --retry-delay 1 --retry-connrefused --output /dev/null --write-out "HTTP %{http_code}\n" http://127.0.0.1:5003/login'

logs:
	tail -f $(DATA_DIR)/logs/valmiki.jsonl

db-check:
	sqlite3 $(DB_LOCAL) 'PRAGMA integrity_check;'

db-pull:
	scp $(DB_REMOTE) $(DB_LOCAL)

db-push:
	scp $(DB_LOCAL) $(DB_REMOTE)

install-service:
	install -m 0644 deploy/valmiki.service /etc/systemd/system/valmiki.service
	systemctl daemon-reload
	systemctl enable --now valmiki
