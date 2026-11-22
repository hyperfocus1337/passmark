# Show the available recipes.
default:
    @just --list

# Watermark images for one recipient, e.g. just mark "Acme BV" scan.jpg --place Bangkok
[positional-arguments]
mark to +files_and_options:
    @to="$1"; shift; uv run --script passmark.py --to "$to" "$@"

# Show all passmark options.
help:
    @uv run --script passmark.py --help
