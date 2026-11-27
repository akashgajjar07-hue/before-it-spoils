.PHONY: setup test validate inspect authorize smoke demo build preview run-all status
setup: ; ./bis setup
test: ; ./bis test
validate: ; ./bis validate
inspect: ; ./bis inspect-data
authorize: ; ./bis authorize
smoke: ; ./bis smoke-test
demo: ; ./bis demo
build: ; ./bis build
preview: ; ./bis preview
run-all: ; ./bis run-all
status: ; ./bis status
