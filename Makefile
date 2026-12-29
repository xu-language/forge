HOST_XU_ROOT ?= $(abspath ../xu)
HOST_XU_BIN := $(HOST_XU_ROOT)/bin/xu
ifeq ($(origin XU), undefined)
ifneq ($(wildcard $(HOST_XU_BIN)),)
XU := $(HOST_XU_BIN)
export XU_ROOT := $(HOST_XU_ROOT)
export XU_STDLIB_ROOT := $(HOST_XU_ROOT)/src
export XUPATH := $(HOST_XU_ROOT)/src
else
XU := xu
endif
endif

ifeq ($(OS),Windows_NT)
FORGE_BIN := build/forge.exe
else
FORGE_BIN := build/forge
endif

APP_SRCS := $(shell find . -maxdepth 3 -name '*.xu' ! -path './tests/*' ! -name '*_test.xu') xu.xun
OUT ?= build/screenshot.png

.PHONY: all build forge app install-app run smoke screenshot test bench verify-layering verify-version verify-standalone check macos-arm64 macos-x64 linux-x64 linux-arm64 linux-riscv64 linux-loongarch64 windows-x64 windows-arm64 xuos-x64 xuos-arm64 all-targets clean

all: build

build: $(FORGE_BIN)

forge: $(FORGE_BIN)

$(FORGE_BIN): $(APP_SRCS)
	@mkdir -p build
	$(XU) build . -o $(FORGE_BIN)

run: $(FORGE_BIN)
	./$(FORGE_BIN)

smoke: $(FORGE_BIN)
	./$(FORGE_BIN) --smoke
	./$(FORGE_BIN) --version
	./$(FORGE_BIN) --caps
	./$(FORGE_BIN) --check main.xu
	./$(FORGE_BIN) --fmt config.xun > /dev/null

screenshot: $(FORGE_BIN)
	./$(FORGE_BIN) --headless --screenshot $(OUT) main.xu

test:
	$(XU) run tests/editor_test.xu
	$(XU) run tests/workbench_test.xu
	$(XU) run tests/perf_test.xu

bench:
	@mkdir -p build
	@rm -f build/forge_perf
	$(XU) build tests/perf_test.xu -o build/forge_perf
	./build/forge_perf

verify-layering:
	python3 scripts/check_layering.py

verify-version:
	python3 scripts/check_version.py

verify-standalone:
	@rm -rf /tmp/forge_standalone_verify && mkdir -p /tmp/forge_standalone_verify
	@rsync -a --exclude='.git' --exclude='build' . /tmp/forge_standalone_verify/
	@cd /tmp/forge_standalone_verify && \
	for t in macos-arm64 macos-x64 linux-x64 linux-arm64 linux-riscv64 linux-loongarch64 windows-x64 windows-arm64 xuos-x64 xuos-arm64; do \
		echo "=== standalone $$t ==="; \
		$(XU) check --target=$$t . || { rm -rf /tmp/forge_standalone_verify; exit 1; }; \
	done
	@rm -rf /tmp/forge_standalone_verify
	@echo "PASS: standalone 10-target forge check clean"

check:
	$(XU) check --target=macos-arm64 .
	$(XU) check --target=macos-x64 .
	$(XU) check --target=linux-x64 .
	$(XU) check --target=linux-arm64 .
	$(XU) check --target=linux-riscv64 .
	$(XU) check --target=linux-loongarch64 .
	$(XU) check --target=windows-x64 .
	$(XU) check --target=windows-arm64 .
	$(XU) check --target=xuos-x64 .
	$(XU) check --target=xuos-arm64 .

macos-arm64: build/forge-macos-arm64
build/forge-macos-arm64: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=macos-arm64 . -o $@

macos-x64: build/forge-macos-x64
build/forge-macos-x64: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=macos-x64 . -o $@

linux-x64: build/forge-linux-x64
build/forge-linux-x64: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=linux-x64 . -o $@

linux-arm64: build/forge-linux-arm64
build/forge-linux-arm64: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=linux-arm64 . -o $@

linux-riscv64: build/forge-linux-riscv64
build/forge-linux-riscv64: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=linux-riscv64 . -o $@

linux-loongarch64: build/forge-linux-loongarch64
build/forge-linux-loongarch64: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=linux-loongarch64 . -o $@

windows-x64: build/forge-windows-x64.exe
build/forge-windows-x64.exe: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=windows-x64 . -o $@

windows-arm64: build/forge-windows-arm64.exe
build/forge-windows-arm64.exe: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=windows-arm64 . -o $@

xuos-x64: build/forge.xex
build/forge.xex: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=xuos-x64 . -o $@

xuos-arm64: build/forge-arm64.xex
build/forge-arm64.xex: $(APP_SRCS)
	@mkdir -p build
	$(XU) build --target=xuos-arm64 . -o $@

all-targets: macos-arm64 macos-x64 linux-x64 linux-arm64 linux-riscv64 linux-loongarch64 windows-x64 windows-arm64 xuos-x64 xuos-arm64

app: $(FORGE_BIN)
	python3 scripts/package.py --target host --bin $(FORGE_BIN) --macos-app --keep-app build/Forge.app

install-app: $(FORGE_BIN)
	python3 scripts/package.py --target host --bin $(FORGE_BIN) --macos-app --keep-app /Applications/Forge.app

clean:
	rm -rf build
