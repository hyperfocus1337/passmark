# Show the available recipes.
default:
    @just --list

# Watermark images for one recipient, e.g. just mark "Acme BV" scan.jpg --place Bangkok
[positional-arguments]
mark to +files_and_options:
    @to="$1"; shift; uv run --script passmark.py --to "$to" "$@"

# Resize images without a watermark: longest side 1200 px, JPEG quality 60.
[positional-arguments]
resize +files_and_options:
    @uv run --script passmark.py --max-size 1200 --quality 60 "$@"

# Show all passmark options.
help:
    @uv run --script passmark.py --help
