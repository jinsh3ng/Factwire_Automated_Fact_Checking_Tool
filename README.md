# 🔍 Factwire — Automated Fact Checking Tool

<img width="1816" height="827" alt="image" src="https://github.com/user-attachments/assets/7cffdfd7-371a-42bb-8e3d-55a0e6d45972" />


## 1. Overview

This was a personal project that I did for a news company. I identified a real pain point in modern newsrooms: fact-checking is slow, manual, and difficult to scale. Journalists had to verify claims one by one — searching the web, cross-referencing sources, and making judgment calls under deadline pressure.

I came up with the problem statement and proposed this as a solution. Factwire automates that workflow end-to-end. Upload a document, and the tool extracts every verifiable claim, searches for evidence, and returns a verdict — supported, contradicted, or unsubstantiated — with sources linked. What might take a journalist hours now takes seconds.

> [!NOTE]
> In this project, Gemini model was chosen specifically for its native Google Search tool integration, which allows the pipeline to retrieve real-time web evidence without needing a separate search API.
> 
## 2. Project Structure

```
FACT_CHECKER/
├── .streamlit/
│   └── secrets.toml          # API key (not committed — see setup)
├── main.py                   # Main Streamlit app
├── scripts.py                # Pipeline logic (extract, search, judge)
├── news_logo.png             # App logo
├── requirements.txt          # Python dependencies
└── README.md
```

## 3. Setup Instructions

1. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

2. Add your Google Gemini API key by creating a `.streamlit/secrets.toml` file:
   ```toml
   API_KEY = "your-gemini-api-key-here"
   ```
   > Alternatively, you can paste your key directly into the sidebar when the app runs.

3. Run the application:
   ```bash
   streamlit run main.py
   ```

---

## 4. How It Works

<img width="1089" height="488" alt="image" src="https://github.com/user-attachments/assets/5d955493-4563-4214-9437-6af55636eaa3" />


| Step | Description |
|------|-------------|
| **01 Extract** | Gemini reads the uploaded PDF and pulls out every verifiable factual claim |
| **02 Search** | Each claim is queried against Google Search for real-world evidence |
| **03 Judge** | Gemini evaluates the evidence and returns a verdict with reasoning and sources |

---
