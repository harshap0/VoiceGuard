# 🛡️ VoiceGuard

**A multilingual, voice-first assistant that helps job seekers screen government recruitment notices for warning signs.**

Works in **Hindi, Gujarati and English**. Built with Streamlit and Gnani Vachana speech-to-text.

---

## Table of Contents

- [Why VoiceGuard](#why-voiceguard)
- [Features](#features)
- [How It Works](#how-it-works)
- [What the Verifier Checks](#what-the-verifier-checks)
- [The Verification Report](#the-verification-report)
- [Safety Design](#safety-design)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [Usage](#usage)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Why VoiceGuard

Fake government job notices, forged PDFs and "pay to get selected" offers target applicants every year. Many of these applicants are more comfortable in a regional language than in English, and checking a notice against official websites is slow and confusing.

VoiceGuard lets a user check a notice by **speaking, pasting text, or sharing a link**, in their own language, and returns a clear, plain-language screening report with links to the official sources to confirm against.

> **Approach:** the verification logic is **rule-based and transparent** (keyword and pattern matching plus an official-domain allow-list), not a black-box language model. Every flag in a report can be traced back to a visible rule.

## Features

| Mode | What you can do |
|---|---|
| 🌐 **Website Link** | Paste a recruitment page or a direct PDF link. VoiceGuard reads it, lists individual recruitment notifications found on that site, and analyses the one you choose. |
| 📝 **Pasted Notice** | Paste the text of a notice or social media post and analyse it. |
| 🎙️ **Ask by Voice** | Record your question in the browser. It is transcribed, then analysed like any other notice. |
| ⚖️ **Compare Notices** | Analyse two notices side by side. |

Other highlights:

- **Three interface languages:** हिन्दी, ગુજરાતી and English, including the full report.
- **Reads webpages and PDF notifications** (up to 50 pages per PDF).
- **Careful wording:** results are labelled preliminary, and an unrecognised domain is never called "fake" automatically.

## How It Works

```
 Voice question ─► Speech-to-text (stt.py) ─┐
 Pasted text ───────────────────────────────┼─► verify_notice() ─► Verification report
 Website / PDF link ─► Safe fetch + pypdf ──┘   (verifier.py)       (Streamlit UI)
```

1. **Input:** voice, pasted text, or a website/PDF link.
2. **Voice:** audio recorded in the browser is transcribed with Gnani Vachana, using `hi-IN`, `gu-IN` or `en-IN` to match the selected language.
3. **Links:** the page is fetched safely, text is extracted from HTML or PDF, and related recruitment links on the same site are offered for selection.
4. **Verification:** the text is analysed by `verify_notice()` in `verifier.py`.
5. **Report:** the result is displayed in the selected language, with links to official sources.

## What the Verifier Checks

`verifier.py` applies these checks to the text:

| Check | How it works |
|---|---|
| **Recruitment language** | Looks for recruitment-related terms in English, Hindi and Gujarati. |
| **Payment warning phrases** | Flags phrases such as requests to send money, "guaranteed job", or paying for selection, in all three languages. |
| **Recruiting body** | Recognises **21 boards and agencies** by keyword, including UPSC, SSC, Railways, IBPS, India Post GDS, GPSC, OJAS Gujarat, several state PSCs, the armed forces and police recruitment. |
| **Government level** | Infers central, state or Delhi government from keywords and the detected board. |
| **Vacancy information** | Extracts vacancy counts, and tags very large spoken claims (for example "1 lakh") as claims. |
| **Advertisement numbers** | Extracts advertisement or notification numbers. |
| **Dates and status** | Extracts dates, finds labelled application start and last dates (English, Hindi and Gujarati labels), and reports the status as **Upcoming**, **Open**, **Closed** or **Unknown**. |
| **Official domain** | Checks whether a link belongs to a domain in the official-source list (exact match or subdomain). |
| **Official source links** | Builds site-restricted search links to the relevant official portals. |

The verdict is one of: **Potential risk detected**, **Insufficient evidence to verify**, or **Recruitment claim detected - verification required**.

## The Verification Report

Each report shows the verdict and analysis, website authenticity, application status, extracted recruitment details, risk indicators, and official sources to check.

> Search links are not proof of authenticity. Always confirm the original official notification and the application dates.

## Safety Design

Because VoiceGuard fetches URLs entered by users, the fetching code includes protections:

- Only `http` and `https` links are accepted
- `localhost`, `.local` hosts and private or non-public IP addresses are blocked
- Responses are limited to 2 MB, with a 15-second timeout
- Extracted text is capped at 20,000 characters
- Only links on the **same website** as the analysed page are offered as discovered notifications
- Official-domain matching accepts only the exact domain or its subdomains, so look-alike domains do not pass

## Tech Stack

| Component | Technology |
|---|---|
| Interface | [Streamlit](https://streamlit.io) |
| Speech-to-text | [Gnani Vachana](https://pypi.org/project/gnani-vachana/) |
| PDF text extraction | [pypdf](https://pypi.org/project/pypdf/) |
| Fetching and HTML parsing | Python standard library (`urllib`, `html.parser`) |
| Configuration | python-dotenv |
| Language | Python |

## Project Structure

```
VoiceGuard/
├── app.py            # Streamlit app: UI, safe page fetching, report display
├── stt.py            # Speech-to-text using Gnani Vachana
├── verifier.py       # Rule-based notice analysis and official-source links
├── sources.py        # OFFICIAL_SOURCES: recognised official sites and domains
├── requirements.txt  # Python dependencies
└── .gitignore
```

## Getting Started

### Prerequisites

- Python 3.9 or later
- A Gnani Vachana API key
- A microphone, for the voice feature

### Installation

```bash
git clone https://github.com/harshap0/VoiceGuard.git
cd VoiceGuard

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

## Configuration

Create a `.env` file in the project root. **Never commit this file.**

```env
GNANI_API_KEY=your-api-key
```

| Variable | Purpose | Required |
|---|---|---|
| `GNANI_API_KEY` | Authenticates speech-to-text requests | Yes, for voice |

## Usage

```bash
streamlit run app.py
```

Open the local URL that Streamlit prints (usually `http://localhost:8501`), choose your language, then pick a method: website link, pasted notice, voice, or compare.

## Application Screenshot

![Uploading Screenshot 2026-12-07 at 11.21.32 AM.jpg…]()


## Limitations

- VoiceGuard is a **preliminary screening tool, not an official authority.** It does not yet confirm that a notice matches an official one, so "official notification confirmed" is not reported automatically. Always verify on the issuing department's website.
- Checks are **keyword and pattern based**. They can miss unusual wording, and a phrase such as "send money" inside a fraud warning may still be flagged.
- Date extraction expects `DD/MM/YYYY`, `DD-MM-YYYY` or `DD Month YYYY` formats.
- **Scanned PDFs** without a text layer cannot be read.
- Only the first 50 PDF pages and the first 20,000 characters of a page are analysed.
- Voice accuracy depends on audio quality and the languages supported by Gnani Vachana.

## Roadmap

- [ ] Connect the claim-versus-official-notice comparison (`compare_claim_with_official_notice` in `verifier.py`) to the interface
- [ ] Automated tests for the verifier and the URL-safety checks
- [ ] Re-validate redirect targets when fetching links
- [ ] OCR support for scanned PDF notices
- [ ] Handle negation, so fraud warnings are not flagged as risks
- [ ] Support more Indian languages and more official sources

## Contributing

Contributions and suggestions are welcome.

1. Fork the repository
2. Create a branch: `git checkout -b feature/your-feature`
3. Commit your changes with a clear message
4. Push and open a pull request

## License

Add a `LICENSE` file (MIT is a common choice) and state it here.

## Author

Built by [harshap0](https://github.com/harshap0).
