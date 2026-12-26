![Zarez](documentation/cover.png)

# Zarez

A soft slab serif for Serbian, in Cyrillic and Latin. Variable, free and open source.

- weights from 400 to 800
- optical sizes from 14 to 40: small text gets wider serifs and looser spacing, titles get finer shapes, and browsers switch by themselves
- Serbian б in its own form, kerning in both scripts
- one 85 KB file for the web

![Character set](documentation/letters.png)

## Languages

Cyrillic for Serbian and Macedonian. Latin for Serbian, Croatian, Bosnian, English, Spanish, Italian, Portuguese, Hungarian, Romanian, Turkish and Swedish. Digits, punctuation and basic mathematics: √ π ∠ ⊥ ∥ ≤ ≥ ≈ ≠ ² ³

Not covered yet: italics, Russian, Ukrainian and Bulgarian, and some Latin letters (ß æ ø œ ł ą ę ř ď).

## Install

**Desktop:** download [the latest release](https://github.com/sterlixlol/zarez/releases/latest) and install the files in `fonts/static`. *Zarez* is for text, *Zarez Display* for titles.

**Web:** copy the file from [`fonts/webfonts`](fonts/webfonts) to your site.

```css
@font-face {
  font-family: Zarez;
  src: url("Zarez[opsz,wght].woff2") format("woff2");
  font-weight: 400 800;
  font-display: swap;
}
```

## Build

The glyphs are drawn in Python, in [`sources/zarez.py`](sources/zarez.py).

```sh
pip install -r sources/requirements.txt
python sources/build.py && python sources/release.py
```

## About

Zarez (зарез) is Serbian for comma. The typeface was made for [Rešeto](https://reseto.rs), practice tests for the Serbian final exam. It was designed with an AI model, GPT-6.3 Astra.

## License

[SIL Open Font License 1.1](OFL.txt). Free for personal and commercial use.
