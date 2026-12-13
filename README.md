# Autonomous Financial Research Agent

Search Apple, NVIDIA and Tesla filings by topic, read each passage in context and download a cited research report. The dashboard starts with Apple's latest available supply chain disclosures. The filing search runs locally without credentials.

![Apple supply chain disclosures](assets/dashboard.png)

## Public demo

[Open the Financial Research Agent](https://filingdesk.streamlit.app/)

The app opens with Apple's supply chain disclosures. Choose **NVIDIA · Export controls**, wait for the question to update, then select **Run research**. Open **Evidence** to check the filing passages. **Download Markdown** saves a report with citations.

The public demo uses the included filing snapshots. It does not have an OpenRouter key. Yahoo Finance is optional and starts off. Avoid entering private information.

To test the deployed app, open **Actions → Public dashboard check → Run workflow** on GitHub. This signed-out Chrome check opens the Apple report, switches to NVIDIA and verifies the downloaded report. It uses the deployed version, so local changes need their own tests.

## Run locally

Use Python 3.12 or 3.14.

```bash
git clone https://github.com/raghu-3113/autonomous-financial-research-agent.git
cd autonomous-financial-research-agent
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app/dashboard.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. For Streamlit Community Cloud, choose `app/dashboard.py` on `main` and Python 3.12. The root requirements file covers the dashboard and CLI.

## Try a question

Choose a sidebar example or type a question about one issuer. Click **Run research**. The **Evidence** tab shows the full matching paragraphs and links to the source. **Workflow checks** shows missing sources and citation checks. **Download Markdown** saves the question, findings, evidence and checks.

| Question | Source |
|---|---|
| What does Apple do? | Item 1, Business |
| What export control risks does NVIDIA disclose? | Item 1A, Risk factors |
| How did Tesla's revenue change in 2024? | Item 7, Management's discussion |
| What is AAPL's stock price? | Yahoo Finance daily close with date |
| Get the latest Tesla news | Yahoo Finance headlines mentioning Tesla or TSLA |

![NVIDIA filing passages](assets/sec_retrieval.png)

## How a report is built

```mermaid
flowchart LR
    Q[Question] --> P[Issuer and intent]
    P --> T[Tool selection]
    T --> F[Local 10-K excerpts]
    T --> Y[Optional Yahoo Finance]
    F --> S[Extracts or model synthesis]
    Y --> S
    S --> V[Citation checks]
    V --> R[Markdown report]
```

LangGraph runs four steps. The planner resolves a company name or ticker and maps the question to a source. The executor ranks paragraphs within that issuer's filing section using keyword overlap, phrase matches and revenue-specific rules. The synthesis step selects a sentence from each matching paragraph. The final step checks the citations and records source failures. A missing result produces an explicit evidence gap.

The coverage percentage measures how many selected tools returned usable records. It says nothing about the completeness of a filing search. [Example workflow checks](assets/validation.png)

## Optional connections

- **Yahoo Finance** sends the ticker to Yahoo via yfinance. Enable it for market data, company profiles and news. Prices may be delayed. News results contain headlines only.
- **OpenRouter** sends the question and selected evidence for synthesis and a second request for citation review. The [free router](https://openrouter.ai/openrouter/free) can select a different model for each request. Availability and rate limits vary. Check the original sources before relying on a claim.

To enable analysis, copy `.env.example` to `.env` beside `requirements.txt`. Set `OPENROUTER_API_KEY` to a [key from OpenRouter](https://openrouter.ai/settings/keys). Keep `OPENROUTER_MODEL=openrouter/free` for free routing. Existing settings take precedence and other models may incur charges. Restart Streamlit, enable **OpenRouter analysis** and check for **Free router** before running a question. If synthesis fails, the dashboard shows a warning and the original excerpts.

The dashboard holds up to five recent questions in the current session. Use **Clear session** to clear them. Anyone with access to a deployed app can use enabled providers. Keep the OpenRouter key off a public instance unless you have access controls and spending limits.

## Filing sources

The eight local snapshots cover fiscal 2024–2026 for Apple and NVIDIA and 2024–2025 for Tesla. Questions use each company’s latest available 10-K by default. Include a fiscal year to search a specific filing. The collection was checked against EDGAR on December 12, 2026 and requires manual updates. Companies use different fiscal calendars.

| Issuer | Fiscal year end | Form 10-K |
|---|---|---|
| Apple | September 26, 2026 | [EDGAR](https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm) |
| Apple | September 27, 2025 | [EDGAR](https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm) |
| Apple | September 28, 2024 | [EDGAR](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) |
| NVIDIA | January 25, 2026 | [EDGAR](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm) |
| NVIDIA | January 26, 2025 | [EDGAR](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/nvda-20250126.htm) |
| NVIDIA | January 28, 2024 | [EDGAR](https://www.sec.gov/Archives/edgar/data/1045810/000104581024000029/nvda-20240128.htm) |
| Tesla | December 31, 2025 | [EDGAR](https://www.sec.gov/Archives/edgar/data/1318605/000162828026003952/tsla-20251231.htm) |
| Tesla | December 31, 2024 | [EDGAR](https://www.sec.gov/Archives/edgar/data/1318605/000162828025003063/tsla-20241231.htm) |

To reproduce the snapshots, save the original HTML files using the matching JSON filename with an HTML extension, such as `AAPL-2026.html`, under `local/`. Run `python app/ingestion/filings.py local`. The importer checks the original SHA-256 digests before extracting text. Tables, fragments and some long paragraphs are omitted. Search may miss synonyms or rank a segment above the company total. Use the linked filing for full context.

The PDFs in `data/correspondence/` are SEC review letters. The archived NVIDIA annual report includes proxy material. The app uses the EDGAR text snapshots for all three companies.

## CLI and tests

```bash
python app/main.py "What supply chain risks does Apple face?" --output outputs/apple.md
python app/main.py "TSLA stock price" --live
python -m unittest discover -s tests -v
```

Use a new output filename for each saved report. Add `--model` to request OpenRouter analysis. To check the eight original routing examples, run `python -m validation.run_validation` from `app/`.

Built by [Raghu Babu](https://github.com/raghu-3113) for financial research and education. Verify findings against the original filings before making investment decisions.
