# 🧾 AI-Powered Receipt Splitter & History Mapper

A containerized Streamlit application built to run locally on a home network (optimized for Raspberry Pi 5). This tool leverages Gemini's vision capability to parse complex receipt layouts, maps shorthand grocery line items to contextual names using persistent local histories, and maintains a clean ledger of household expenses.

## 🚀 Key Features
* **Zero-Cloud Ledger:** Keeps all parsed spending history and item mappings locally on your hardware.
* **LLM Vision Parsing:** Passes high-fidelity receipt photos directly to Gemini to extract clean tabular items, costs, and tax breakdowns.
* **Smart Memory-Mapping:** Learns how you categorize or assign short-hand items over time so future runs require zero manual input.
* **Dockerized for Homelabs:** Ready to deploy as an automated, auto-starting service.

---

## 🛠️ Tech Stack
* **Frontend/UI:** Streamlit
* **Processing runtime:** Python 3.11
* **Fast Dependency Manager:** Astral `uv`
* **Infrastructure:** Docker & Docker Compose
* **Core Engine:** Google Gemini Pro Vision API

---

## 💾 Quick Start

### 1. Prerequisites
Make sure Docker and Docker Compose are installed on your host machine.

### 2. Clone and Configure
Clone this repository to your host environment, then open `docker-compose.yml` to supply your API credentials:

```yaml
environment:
  - GEMINI_API_KEY=your_actual_gemini_api_key_from_google_ai_studio
```
### 3. Initialize Target Storage Files
Docker bind mounts require local files to exist on the host system before initialization, otherwise they are mistakenly mounted as directories. Initialize empty tracking files by running:

```Bash
touch mapping_history.json ledger.csv
echo "Date,Item,Amount,Paid By,Split" > ledger.csv
```
### 4. Build and Run
Spin up the service using Docker Compose:

```Bash
docker compose up -d --build
```
The application will now be live on your home network at http://<your-host-ip>:8501 (or http://<hostname>.local:8501 if mDNS is configured).