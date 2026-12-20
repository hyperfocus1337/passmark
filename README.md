# passmark

passmark puts a watermark on scans of ID documents, such as a passport or an ID card. The watermark tells who receives the copy, where, and when. If a copy leaks, the watermark shows where it came from, and it is harder to use the copy for a different purpose.

The watermark is a diagonal grid of text over the full image:

```text
ONLY FOR ACME BV
Bangkok · 2026-11-22
```

passmark writes the text into the pixels and removes all metadata (EXIF, GPS location, camera data) from the output.

## Requirements

- [uv](https://docs.astral.sh/uv/): runs the script and installs its dependencies (Pillow and pillow-heif) the first time.
- [just](https://just.systems/) (optional): gives short commands for the script.

## Usage

Watermark one scan for one recipient:

```sh
just mark "Acme BV" passport.jpg
```

The first argument is the recipient. All other arguments go to the script unchanged, so you can give more files and options:

```sh
just mark "example.com" passport-front.jpg passport-back.heic --place "Bangkok" --date 2026-11-22
```

Resize a scan without a watermark, for example for an upload form with a file size limit. `just resize` sets the longest side to 1200 pixels and the JPEG quality to 60, and removes all metadata:

```sh
just resize passport.jpg
```

An option that you give replaces the preset, for example `just resize passport.jpg --quality 50`. To watermark and resize in one step, add the options to `just mark`:

```sh
just mark "Acme BV" passport.jpg --max-size 1600 --quality 70
```

Without just, run the script directly:

```sh
./passmark.py passport.jpg --to "Acme BV" --place "Bangkok"
```

Show all options:

```sh
just help
```

## Options

| Option       | Default           | Description                                                                                                                                                |
| ------------ | ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--to`       | none              | Recipient or website that gets the copy. `just mark` sets it from its first argument. Without it, passmark adds no watermark and `--max-size` is required. |
| `--place`    | none              | Location on the second line, for example `"Bangkok, TH"`.                                                                                                  |
| `--date`     | today             | Date on the second line and in the file name, as `YYYY-MM-DD`.                                                                                             |
| `--color`    | `200,0,0`         | Text color as `R,G,B`, each value 0 to 255.                                                                                                                |
| `--opacity`  | `0.35`            | Text opacity, from 0 (invisible) to 1 (solid).                                                                                                             |
| `--angle`    | `30`              | Angle of the text in degrees.                                                                                                                              |
| `--font`     | system bold font  | Path to a `.ttf` or `.otf` font.                                                                                                                           |
| `--max-size` | no change         | Longest side of the output in pixels. passmark only makes an image smaller.                                                                                |
| `--quality`  | `90`              | JPEG quality, from 1 (smallest file) to 95 (best image).                                                                                                   |
| `--out`      | next to the input | Output file. You can use it only with one input file.                                                                                                      |

## Input and output

passmark reads JPEG, PNG, HEIC (iPhone photos) and WebP files. The input file does not change. If one file in a batch fails, passmark shows `✗` with the error for that file and continues with the next file.

passmark writes each output next to its input:

| Command        | Output name                     | Example                           |
| -------------- | ------------------------------- | --------------------------------- |
| With `--to`    | `<name>_<recipient>_<date>.jpg` | `passport_acme-bv_2026-11-22.jpg` |
| Without `--to` | `<name>_resized.jpg`            | `passport_resized.jpg`            |

To get a PNG, give `--out` a file name that ends in `.png`. `--quality` has no effect on a PNG.

## Type check

The project uses [pyrefly](https://pyrefly.org/). `pyrefly.toml` points pyrefly to the uv environment of the script. Create that environment once before the first check:

```sh
uv sync --script passmark.py
pyrefly check
```
