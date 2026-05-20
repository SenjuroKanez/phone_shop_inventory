# RepairManager - Deployment Checklist

Production deployment guide for RepairManager.

## Pre-Deployment Requirements

### System Requirements
- [ ] System meets minimum specs (CPU: i5+, RAM: 4GB, Storage: 500MB)
- [ ] Python 3.10+ installed
- [ ] Administrator/root access for installation
- [ ] Stable internet connection (one-time for dependencies)

### Security Requirements
- [ ] Master key generation completed
- [ ] Master key backed up securely
- [ ] QR code scanned into password manager
- [ ] Backup encryption key stored offline
- [ ] File permissions verified (600 on key files)

### Hardware Requirements
- [ ] SSD recommended (faster encryption operations)
- [ ] UPS/battery backup available
- [ ] Backup drive prepared (if using automated backups)

## Installation Steps

### 1. Prepare Environment

**Windows**:
```powershell
# Create directory
mkdir "C:\Program Files\RepairManager"
cd "C:\Program Files\RepairManager"

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

**macOS/Linux**:
```bash
# Create directory
mkdir -p ~/Applications/RepairManager
cd ~/Applications/RepairManager

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Build Executable

**Choose based on platform**:

**Option A: Development Mode** (for testing)
```bash
python ui_main.py
```

**Option B: Production Executable**

Windows:
```powershell
.\build.bat
# Output: dist\RepairManager.exe
```

macOS/Linux:
```bash
chmod +x build.sh
./build.sh
# Output: dist/RepairManager or dist/RepairManager.app
```

### 3. First Run Configuration

```
1. Launch RepairManager
2. Master Key Generation Screen appears
3. Master key displayed (64 hex characters)
4. QR code shown
5. Save both securely:
   - Screenshot of text (print & store)
   - Scan QR code to password manager
   - Store in safe/vault
6. Click "I Have Saved My Key Securely"
7. Database initializes
8. Application ready for use
```

### 4. Verify Installation

```bash
# Test database connection
python -c "from database import DatabaseManager; from security import SecurityManager; s = SecurityManager(); d = DatabaseManager(s); d.initialize(); print('✓ Database OK')"

# Test decryption tool
python decrypt_logs.py verify

# Test audit logging
python decrypt_logs.py verify  # Should pass
```

## Security Deployment

### Securing the Installation

**File Permissions**:
```bash
# Unix-like systems
chmod 600 repair_key.json
chmod 600 repair.db
chmod 644 audit.log

# Verify
ls -l repair*
```

**Directory Permissions**:
```bash
# Restrict directory access
chmod 700 ~/.repair-manager

# Windows (PowerShell)
icacls "C:\Program Files\RepairManager" /inheritance:r /grant:r "%USERNAME%:F"
```

### Backup Strategy

**Local Daily Backup**:
```bash
# Create backup script
cat > backup_repair.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="$HOME/.repair-manager-backups"
mkdir -p "$BACKUP_DIR"
cp "$HOME/.repair-manager/repair.db" "$BACKUP_DIR/repair.db.$(date +%Y%m%d)"
# Keep 30 days
find "$BACKUP_DIR" -mtime +30 -delete
EOF

chmod +x backup_repair.sh

# Linux/macOS cron (run daily at 2 AM)
0 2 * * * /home/user/backup_repair.sh
```

**Offline Backup** (Weekly):
```bash
# Create encrypted backup archive
tar czf repair-backup-$(date +%Y%m%d).tar.gz \
    $HOME/.repair-manager/repair.db \
    $HOME/.repair-manager/audit.log \
    $HOME/.repair-manager/.audit_hash

# Store on external drive
cp repair-backup-*.tar.gz /mnt/backup-drive/
```

### Master Key Recovery

**If Master Key is Lost**:

1. **From QR Code Backup**:
   ```
   1. Retrieve QR code from password manager
   2. Scan to get master key
   3. Use: python decrypt_logs.py verify -k YOUR_KEY
   4. If verification passes, recreate key file
   ```

2. **From Password Manager**:
   ```
   1. Retrieve key text from 1Password/Vaultwarden
   2. Validate: python decrypt_logs.py verify -k KEY
   3. Restore key file: python restore_key.py -k KEY
   ```

3. **Emergency Recovery** (no backup):
   ```
   1. Restore database from backup
   2. Wipe old key file: rm repair_key.json
   3. Restart application
   4. Generate new master key
   5. Restore from backup after new key setup
   ```

## Testing Checklist

### Functionality Tests
- [ ] Application starts without errors
- [ ] Master key displays on first run
- [ ] QR code scans successfully
- [ ] Database initializes correctly
- [ ] Inventory items can be added
- [ ] Items appear in table immediately
- [ ] Search filtering works in real-time
- [ ] Edit dialog opens and saves changes
- [ ] Delete confirmation works
- [ ] Storefront items can be added
- [ ] Export JSON contains correct data
- [ ] Audit logs display entries
- [ ] Logs appear with <1s latency

### Performance Tests
- [ ] Startup time: <3 seconds
- [ ] Add item: <100ms
- [ ] Search: <100ms per keystroke
- [ ] Table scroll: smooth (60fps)
- [ ] Delete item: <100ms
- [ ] Export JSON: <200ms

### Security Tests
- [ ] Master key file: 600 permissions
- [ ] Database file: 600 permissions
- [ ] Audit log: 644 permissions
- [ ] Encryption working: `openssl enc -d` fails
- [ ] Integrity check passes: `decrypt_logs.py verify`
- [ ] Tamper detection: Modify audit.log, reopen app
- [ ] No clear passwords in logs
- [ ] No sensitive data in UI errors

### Backup Tests
- [ ] Database backup restores completely
- [ ] Audit log backup readable
- [ ] Encryption key recoverable
- [ ] Offline backup file encrypted
- [ ] Restore from 1-week backup works

## Production Deployment

### On Company Workstations

**Step 1: Build Executable**
```bash
# Build on distribution machine
cd /path/to/repair-manager
./build.sh  # or build.bat for Windows

# Test
./dist/RepairManager
```

**Step 2: Distribute**
```bash
# Create installer package
# Windows: Use build output exe
# macOS: Codesign .app and create .dmg
# Linux: Create AppImage

# Option: Use internal package manager
# Windows: Upload to WSUS
# macOS: Use Munki/Jamf
# Linux: Create .deb or .rpm
```

**Step 3: Deploy to Users**
```
1. User runs installer
2. Creates program shortcut
3. On first launch:
   - Master key generated
   - User saves key securely
   - Database initialized
4. Verify in Task Manager/Activity Monitor
```

### System Integration

**Windows Registry**:
```powershell
# Optional: Add context menu
reg add "HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.db" /v RepairManager /d "RepairManager.exe"
```

**macOS Launch Agent**:
```xml
<!-- ~/.LaunchAgents/com.repairshop.repairmanager.plist -->
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.repairshop.repairmanager</string>
    <key>Program</key>
    <string>/Applications/RepairManager/RepairManager</string>
    <key>RunAtLoad</key>
    <false/>
</dict>
</plist>
```

**Linux Desktop Entry**:
```ini
# /usr/share/applications/repairmanager.desktop
[Desktop Entry]
Version=1.0
Type=Application
Name=RepairManager
Exec=/opt/repairmanager/RepairManager
Icon=repairmanager
Categories=Business;
```

### Monitoring and Maintenance

**Daily Checks**:
- [ ] Application running without errors
- [ ] No suspicious audit log entries
- [ ] Database file size normal (<500MB)
- [ ] Backup completed successfully

**Weekly Checks**:
- [ ] Integrity verification passes
- [ ] No performance degradation
- [ ] Backups on external drive complete

**Monthly Checks**:
- [ ] Database VACUUM performed
- [ ] Indices rebuilt
- [ ] Log files archived
- [ ] Security updates applied

## Troubleshooting Deployment Issues

### Issue: Application Won't Start

**Solutions**:
```bash
# Check Python installation
python --version

# Verify dependencies
pip list | grep -E "PyQt6|sqlcipher"

# Check file permissions
ls -la repair*.db repair*.json

# Run with debug output
python ui_main.py --debug
```

### Issue: Database Locked

**Solutions**:
```bash
# Check for running processes
lsof | grep repair.db  # macOS/Linux
Get-Process | grep RepairManager  # Windows

# Kill stray processes
pkill -f RepairManager

# Reset file lock
rm repair.db-shm
rm repair.db-wal

# Restart application
```

### Issue: Master Key Lost

**Solutions**:
1. Check password manager backups
2. Check printed copies
3. Restore from encrypted backup
4. Contact security administrator
5. Perform emergency wipe (data loss)

### Issue: Audit Log Integrity Failed

**Critical Security Issue**:
```bash
# IMMEDIATELY:
# 1. Stop application
# 2. Preserve audit log for investigation
# 3. Restore from clean backup
# 4. Investigate unauthorized access
# 5. Review network logs
# 6. Contact security team

# Investigation
python decrypt_logs.py export -k KEY -o forensics.json
```

## Rollback Procedure

If deployment fails or security issue discovered:

**Step 1: Stop All Instances**
```bash
pkill -f RepairManager
pkill -f decrypt_logs
```

**Step 2: Restore from Backup**
```bash
cp repair.db.backup repair.db
cp audit.log.backup audit.log
cp .audit_hash.backup .audit_hash
```

**Step 3: Verify Integrity**
```bash
python decrypt_logs.py verify
```

**Step 4: Restart Application**
```bash
python ui_main.py
```

**Step 5: Document Incident**
```
Date: 2025-11-19
Time: 14:30 UTC
Issue: Deployment rollback
Reason: [Security issue/Data corruption/etc]
Action: Restored from backup
Status: Recovered successfully
Investigation: [Pending/Complete]
```

## Version Control and Updates

**Before Updates**:
```bash
# Full backup
cp repair.db repair.db.pre-update
cp audit.log audit.log.pre-update

# Export current data
python decrypt_logs.py export -k YOUR_KEY -o audit_pre_update.json
```

**During Update**:
```bash
# 1. Stop application
# 2. Backup current version
# 3. Deploy new version
# 4. Run migrations (if any)
# 5. Test thoroughly
# 6. Monitor for issues
```

**After Update**:
```bash
# Verify functionality
python -m pytest test_security.py -v

# Check integrity
python decrypt_logs.py verify

# Verify data consistency
python -c "from database import DatabaseManager; from security import SecurityManager; db=DatabaseManager(SecurityManager()); db.initialize(); print(f'Items: {len(db.get_all_inventory())}')"
```

## Compliance and Audit

**Maintain Documentation**:
- [ ] Installation logs
- [ ] Master key backup confirmation
- [ ] Security certification (if required)
- [ ] Audit log exports (monthly)
- [ ] Backup verification logs
- [ ] Incident reports

**Generate Monthly Audit Report**:
```bash
python decrypt_logs.py export -k KEY -o audit_report_$(date +%Y%m).json

# Archive
zip audit_archive_$(date +%Y%m).zip audit_report_*.json

# Store securely
cp audit_archive_*.zip /mnt/secure-storage/audit-reports/
```

---

**Deployment Checklist Version**: 1.0.0
**Last Updated**: 2025-11-18
**Next Review**: 2025-12-18
