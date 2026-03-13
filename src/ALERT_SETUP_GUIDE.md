# 🚨 Alert Notification System Setup Guide

## Overview
The Baby Monitor AI now includes SMS and Email notifications when a baby cry is detected.

## Features
✅ SMS notifications via Twilio  
✅ Email notifications via Gmail SMTP  
✅ 30-second cooldown to prevent spam  
✅ Non-blocking, error-resilient  
✅ Console logging for debugging  

---

## STEP 1: Create .env File

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

---

## STEP 2: Configure Twilio (SMS)

### Get Twilio Credentials

1. Sign up at https://www.twilio.com/try-twilio (free trial available)
2. Get your credentials from the Twilio Console:
   - **Account SID** (starts with AC...)
   - **Auth Token**
   - **Twilio Phone Number** (format: +1234567890)

3. Update `.env`:
```
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_PHONE=+1234567890
PARENT_PHONE=+91XXXXXXXXXX
```

### Free Trial Notes
- Twilio trial accounts can only send SMS to verified phone numbers
- Verify your parent phone number in Twilio Console → Phone Numbers → Verified Caller IDs

---

## STEP 3: Configure Gmail (Email)

### Generate Gmail App Password

**IMPORTANT:** You CANNOT use your regular Gmail password. You must create an App Password.

1. Go to your Google Account: https://myaccount.google.com/
2. Enable 2-Step Verification (Security → 2-Step Verification)
3. Generate App Password:
   - Go to Security → 2-Step Verification → App passwords
   - Select "Mail" and "Windows Computer"
   - Click "Generate"
   - Copy the 16-character app password (remove spaces)

4. Update `.env`:
```
EMAIL_USER=youremail@gmail.com
EMAIL_PASS=abcd efgh ijkl mnop  # 16-char app password
PARENT_EMAIL=parentemail@gmail.com
```

---

## STEP 4: Test Configuration

### Without Credentials (Testing Mode)
If you don't configure credentials, the system will:
- ⚠️ Print warning messages to console
- ✅ Continue functioning normally
- ✅ Still log alerts to database

### With Full Configuration
When credentials are set:
- 📱 SMS sent to PARENT_PHONE
- 📧 Email sent to PARENT_EMAIL
- ✅ Console confirmation logs
- ⏳ 30-second cooldown enforced

---

## How It Works

### Trigger Condition
Alert is sent when:
1. **Audio is LOUD** (detected by microphone)
2. **Baby is VISIBLE** (detected by vision AI)
3. **Cooldown has elapsed** (30 seconds since last alert)

### Alert Flow
```
Baby Cry Detected (Audio + Vision)
    ↓
Check Cooldown (30s)
    ↓
Send SMS (Twilio)
    ↓
Send Email (Gmail)
    ↓
Log to Database
    ↓
Console Confirmation
```

---

## Testing the System

1. **Start the server:**
   ```bash
   python main.py
   ```

2. **Open Baby Unit:**
   ```
   http://localhost:8080/camera
   ```

3. **Enable camera and microphone**

4. **Trigger alert:**
   - Make sure baby is visible in camera
   - Play a loud sound or baby cry audio

5. **Check console for logs:**
   ```
   🚨 ALERT TRIGGERED: Baby Cry Detected (Confidence: 85%)
   ✅ SMS SENT: SM...
   ✅ EMAIL SENT
   ```

---

## Troubleshooting

### SMS Not Sending
- ✓ Check TWILIO credentials in `.env`
- ✓ Verify parent phone number in Twilio Console
- ✓ Check console for error messages
- ✓ Ensure phone number format: +91XXXXXXXXXX

### Email Not Sending
- ✓ Use App Password, NOT regular Gmail password
- ✓ Enable 2-Step Verification first
- ✓ Check EMAIL_USER and EMAIL_PASS in `.env`
- ✓ Verify no spaces in app password

### Alerts Not Triggering
- ✓ Ensure baby is visible in camera
- ✓ Check that microphone is enabled
- ✓ Verify audio threshold is being crossed
- ✓ Check 30-second cooldown hasn't blocked alert

---

## Production Deployment

### Security Best Practices
1. **Never commit .env to git**
   - Already in .gitignore
   - Use .env.example as template

2. **Use environment-specific credentials**
   - Development: Test phone/email
   - Production: Real parent contact

3. **Monitor alert frequency**
   - Adjust cooldown if needed
   - Check for false positives

### Customization

**Change cooldown period:**
```env
ALERT_COOLDOWN=60  # seconds
```

**Modify alert message:**
Edit `send_sms_alert()` and `send_email_alert()` in `main.py`

---

## Support

For issues:
1. Check console logs for error messages
2. Verify .env configuration
3. Test Twilio/Gmail credentials separately
4. Review DEMO_GUIDE.md for system overview

---

## Summary

✅ SMS + Email notifications implemented  
✅ Non-blocking, production-ready  
✅ Graceful error handling  
✅ 30-second spam protection  
✅ Easy credential configuration  

The system will work with or without credentials configured!
