# bid-demos 统一任务入口：make test / make demo / make lint
GO ?= go
PY ?= python3

test:
	cd 160472-assetcheck && $(GO) test ./...
	cd 160510-ticketcheck && $(PY) -m unittest discover
	cd 160504-paperassist && $(PY) -m unittest discover

lint:
	cd 160472-assetcheck && $(GO) vet ./... && test -z "$$($(GO) fmt ./... 2>/dev/null; gofmt -l .)"
	cd 160510-ticketcheck && $(PY) -m compileall -q ticketcheck
	cd 160504-paperassist && $(PY) -m compileall -q paperassist

demo:
	cd 160472-assetcheck && $(GO) run ./cmd/assetcheck --input sample_assets.csv --today 2026-01-01 || test $$? -eq 1
	cd 160510-ticketcheck && $(PY) -m ticketcheck check samples/ticket_bad.txt || test $$? -eq 1
	cd 160504-paperassist && $(PY) -m paperassist brief open world intrusion detection | head -20
