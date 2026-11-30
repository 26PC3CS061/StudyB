# StudyB (Streamlit Python Edition)

Single-file Python Streamlit edition of **StudyB** with zero subfolders — ready to upload directly to GitHub and deploy on **Streamlit Community Cloud** (`share.streamlit.io`).

## Files in Root (No Subfolders)
- `app.py` — Full StudyB app (Browser Voice Capture, Transcript Review, Online Claude AI + Offline Local Quiz Engine, Spoken Read-Aloud, Saved Sessions, and `.md` Export)
- `requirements.txt` — Python dependencies (`streamlit`)
- `README.md` — Setup & deployment guide

## Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Upload `app.py`, `requirements.txt`, and `README.md` directly to the root of `26PC3CS061/StudyB` on GitHub.
2. On `share.streamlit.io/deploy`, select `26PC3CS061/StudyB`, branch `main`, and main file path `app.py`.
3. Click **Deploy** (works immediately in Offline Local mode; optionally add `ANTHROPIC_API_KEY` in Streamlit **App Settings → Secrets** for Online AI mode).
