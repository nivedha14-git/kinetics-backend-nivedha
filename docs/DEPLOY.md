
# Alternative: Render.com (No Credit Card Required)

## Deploy to Render

### 1. Push code to GitHub
```powershell
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USER/kinetics.git
git push -u origin main
```

### 2. Deploy on Render
1. Go to https://render.com and sign up (free, no card)
2. Click **New → Web Service**
3. Connect your GitHub repo
4. Configure:
   - **Name**: `kinetics-bot`
   - **Runtime**: Docker
   - **Plan**: Free
5. Add Environment Variable:
   - `TELEGRAM_BOT_TOKEN` = `7922215460:AAGTdi3Qcgx3hqA2XZlc5s1B_pRg5q84CW4`
6. Click **Create Web Service**

### 3. Register Webhook
```powershell
python scripts/register_webhook.py https://kinetics-bot.onrender.com
```

## Render Free Tier

- 750 hours/month
- Sleeps after 15 min inactivity
- Auto-wakes on request (may take ~30s)
