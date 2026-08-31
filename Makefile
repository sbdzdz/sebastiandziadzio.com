.PHONY: build check serve clean new

build:
	python3 build.py

# what CI runs before it will deploy; needs dist/, so it builds first
check: build
	python3 check_links.py

serve: build
	@echo "http://localhost:8000"
	@python3 -m http.server 8000 -d dist

clean:
	rm -rf dist

# make new SLUG=my-post-title
new:
	@test -n "$(SLUG)" || (echo "usage: make new SLUG=my-post-title" && exit 1)
	@printf -- '---\ntitle: \ndate: %s\nsummary: \n---\n\n' "$$(date +%%F)" \
	  > posts/$$(date +%%F)-$(SLUG).md
	@echo "created posts/$$(date +%%F)-$(SLUG).md"
