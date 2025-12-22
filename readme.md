# 🇵🇰 *Phone-Repair Inventory System*  
> *"Jab tak phone tootay rahein gay, roti aur encryption dono chaltay rahein gay."*

![Repair Vibes](https://media.giphy.com/media/3o7TKwmnDgQb5jemjK/giphy.gif)

---

## 📁 Repo Structure  
📦 phone_shop_inventory  
├── 🐍 `src/` → actual code (import more, debug less)  
├── 🔐 `decrypt_standalone.py` → *"master key do, SQLite lo"*  
├── 🚀 `build.py` → MSI banay ga, Windows ki phir khair nahin  
├── ☁️ `service_account.json` → Google Drive: *"backup do, chup chap"*  
└── 📄 `README.md` → yahin par khare ho, parh lo  

---

## 🧠 What Is This?  
A **fully-offline, encrypted, month-rotating, Google-Drive-auto-backing, tray-icon-wala** inventory system for **phone-repair dukaandaars** who:  
- hate paperwork ✅  
- love encryption ✅  
- forget to backup ✅  

*Features ka dharna hai bc:*  
- **1-month max DB life** – automatic new file `inventory-YYYY-MM.db.enc`  
- **Nightly upload** to Drive (banday sonay hon, backup khud hota rahey)  
- **Month-end snapshot** – *"delete mat karna, kaam par hai"*  
- **Standalone decrypt** – open any old DB with just the master key  
- **Windows service** – reboot? who dis – auto-start again  

---

## 🧰 Tech Stack  
| Component | Mood | Purpose |  
|-----------|------|---------|  
| 🐍 Python | Chill | Bottle web UI, encryption, Google API *"import kiya toh hoga na"* |  
| 🔐 Fernet | Paranoid | AES-128-CBC + HMAC – *"TikTok se zyada secure"* |  
| ☁️ Google Drive API | Kanjoos | Free 15 GB – *"backup bhai, paisay nahin"* |  
| 🪟 cx_Freeze | Serious | MSI installer – *"Next-Next-Finish, ab bolo"* |  

---

## 🤝 How to Use  

1. **Clone** (warna zip download kar lo, hum nahin bolay gay):  
   ```bash
   git clone https://github.com/<user>/phone_shop_inventory.git
   cd phone_shop_inventory
   ```

2. **Install dependencies** (venv bana lo, warna DLL ka darr rahey ga):  
   ```bash
   python -m venv lla
   lla\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Run** (master key yaad rakhna – *"bhool gaye toh DB khuda bhi nahin khole ga"*):  
   ```bash
   python src/main.py
   ```
   Browser khulay ga `http://localhost:8080` – *"UI dekh kar ankhain khuli reh jaayein gi"*

4. **Build installer** (dost ko dena hai toh):  
   ```bash
   python build.py bdist_msi
   ```
   MSI milay ga `dist\` folder mein – *"Next-Next-Finish, ab bolay MSI kaisa hai?"*

---

## 🔓 Decrypt Any Old DB (Standalone)  
Master key hai? bas phir:  
```bash
python decrypt_standalone.py inventory-2025-12.db.enc
```  
→ `inventory-2025-12.db` niklay ga – SQLite browser mein kholo, *"data dekh kar khushi ke ansu"*

---

## 📅 Monthly Rollover Logic  
- **Last day of month** (or ≥ 31 days) → new encrypted file `inventory-YYYY-MM.db.enc`  
- **Old file** untouched – *"history ka respect karte hain"*  
- **Month-end copy** pushed to Drive – *"forever-ke-liye-cloud-mein-qaid"*

---

## 🎯 Goals Achieved  
✅ **Survive reboot** – Windows service  
✅ **Survive amnesia** – Google Drive backup  
✅ **Survive curiosity** – standalone decrypt  
✅ **Survive semester** – grade acha aaye ga InshAllah  

---

## 🧿 Bonus Meme  
When customer asks *"kya mere phone ka data recover ho sakta hai?"*  
You: *"Sir, bas backup nahin kiya tha… oh wait, meray pass hai!"*

---

## 😎 Author  
@SenjuroKanez – *"Code kar, backup chor, GPA soar."*  

📍 Made in Pakistan 🇵🇰  
🖤 Star ⭐ kar do – *"warna next semester mein recursive nightmare bhejoon ga"*