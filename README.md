# Speed Test Backend

A FastAPI backend service that performs website speed tests using Lighthouse.

## Setup

1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Install Node.js dependencies (for Lighthouse):
   ```bash
   npm install
   ```

3. Make sure Google Chrome is installed on your system.

## Running

```bash
uvicorn main:app --reload
```

## API

- `GET /` - Health check
- `GET /api/speedtest?url=<URL>` - Run speed test on the given URL

Returns both mobile and desktop Lighthouse reports.