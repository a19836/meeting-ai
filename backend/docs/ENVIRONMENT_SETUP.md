# Environment Setup for Development

## Secret Configuration (config.local.yaml)

This project uses a two-file configuration system to keep secrets out of version control:

### Files

- **`config.yaml`** (committed to git)
  - Base configuration shared by all developers
  - No sensitive data (all API keys are empty strings)
  - Safe to commit

- **`config.local.yaml`** (git-ignored, local only)
  - Your personal API keys and tokens
  - **Never committed** (listed in `.gitignore`)
  - Created locally on your machine

### Setup Steps

1. **Copy the example config:**
   ```bash
   cp config.example.yaml config.local.yaml
   ```

2. **Add your secrets to `config.local.yaml`:**
   ```yaml
   summary:
     api_key: "sk-proj-YOUR_ACTUAL_OPENAI_KEY_HERE"

   whisper:
     pyannote_auth_token: "hf_YOUR_ACTUAL_HF_TOKEN_HERE"
   ```

3. **Start the backend:**
   ```bash
   python3 -m meeting_ai.main
   ```

The config loader will automatically:
1. Load `config.yaml` first (base configuration)
2. Merge `config.local.yaml` on top (your secrets override)
3. Use the merged configuration

### How It Works

When you run the application, the `Config` class:
- Loads `backend/config.yaml` (project root)
- Checks if `backend/config.local.yaml` exists
- If it does, recursively merges local values into the base config
- Local values override base values

### Security Notes

⚠️ **Important:**
- **Never commit `config.local.yaml`** — it's in `.gitignore` for a reason
- **Never share your API keys** — keep them private to your machine
- If you accidentally commit secrets, rotate them immediately
- Use strong, unique tokens for each API service

### Alternative: Environment Variables

You can also set values via environment variables instead of `config.local.yaml`:
- `OPENAI_API_KEY` - OpenAI API key
- `HUGGINGFACE_HUB_TOKEN` - Hugging Face authentication token

For summaries, Meeting AI first checks `summary.api_key`. If it is empty and
`summary.api_key_env_name` is set (default: `OPENAI_API_KEY`), it reads the API
key from that system environment variable.

If both `config.local.yaml` and env vars are set, the config file takes precedence.

### Testing the Setup

```bash
cd backend
python3 -c "
import sys
sys.path.insert(0, 'src')
from meeting_ai.config import Config
config = Config.load()
print('API Key configured:', bool(config['summary']['api_key']))
print('API Key env fallback name:', config['summary'].get('api_key_env_name'))
print('HF Token configured:', bool(config['whisper']['pyannote_auth_token']))
"
```

Expected output when properly configured:
```
API Key configured: True
HF Token configured: True
```

