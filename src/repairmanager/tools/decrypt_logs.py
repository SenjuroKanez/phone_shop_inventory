#!/usr/bin/env python3
"""
Developer tool for decrypting RepairManager audit logs.
For authorized personnel only.
"""

import sys
import argparse
import json
from pathlib import Path
from repairmanager.core.security import SecurityManager


def decrypt_command(args):
    """Decrypt specific audit log entries."""
    if not args.key:
        print("Error: Master key required for decryption (-k/--key)")
        return 1

    security = SecurityManager(app_root=args.database_dir)
    security._master_key = args.key

    # Verify key validity
    try:
        test_data = security.encrypt_data("test")
        security.decrypt_data(test_data)
    except Exception as e:
        print(f"Error: Invalid master key - {str(e)}")
        return 1

    log_file = security.audit_log_path

    if not log_file.exists():
        print(f"Error: Audit log not found at {log_file}")
        return 1

    print("Decrypted Audit Log Entries")
    print("=" * 70)

    with open(log_file, 'r') as f:
        lines = f.readlines()

    current_entry = []
    encrypted_data = None

    for line in lines:
        line = line.rstrip('\n')

        if line.startswith('🔒'):
            # Extract encrypted data hash
            encrypted_data = line.replace('🔒 ', '').split(' (')[0]

        elif line and not line.startswith(' ') and current_entry:
            # New entry starts
            print_entry(current_entry, encrypted_data, security, args.show_encrypted)
            current_entry = [line]
            encrypted_data = None

        elif line:
            current_entry.append(line)

    # Print last entry
    if current_entry:
        print_entry(current_entry, encrypted_data, security, args.show_encrypted)

    return 0


def verify_command(args):
    """Verify audit log integrity."""
    security = SecurityManager(app_root=args.database_dir)

    if not security.audit_log_path.exists():
        print("Error: Audit log not found")
        return 1

    is_valid = security.verify_audit_log_integrity()

    if is_valid:
        print("✓ Audit log integrity verified")
        print("No tampering detected")
        return 0
    else:
        print("✗ Audit log integrity check FAILED")
        print("The audit log may have been tampered with!")
        return 1


def export_command(args):
    """Export audit log to JSON format."""
    if not args.key:
        print("Error: Master key required for export (-k/--key)")
        return 1

    security = SecurityManager(app_root=args.database_dir)
    security._master_key = args.key

    # Verify key
    try:
        test_data = security.encrypt_data("test")
        security.decrypt_data(test_data)
    except Exception:
        print("Error: Invalid master key")
        return 1

    log_file = security.audit_log_path

    if not log_file.exists():
        print("Error: Audit log not found")
        return 1

    # Parse and export
    entries = []

    with open(log_file, 'r') as f:
        lines = f.readlines()

    current_entry = {}
    encrypted_data = None

    for line in lines:
        line = line.rstrip('\n')

        if line.startswith('🔒'):
            encrypted_data = line.replace('🔒 ', '').split(' (')[0]

        elif line and not line.startswith(' ') and current_entry:
            # Parse line
            parts = line.split(' | ')
            if len(parts) >= 5:
                current_entry = {
                    "timestamp": parts[0],
                    "user": parts[1],
                    "action": parts[2],
                    "table": parts[3],
                    "details": parts[4],
                    "encrypted_data_present": encrypted_data is not None
                }
                entries.append(current_entry)
                encrypted_data = None

        elif line and not line.startswith(' '):
            parts = line.split(' | ')
            if len(parts) >= 5:
                current_entry = {
                    "timestamp": parts[0],
                    "user": parts[1],
                    "action": parts[2],
                    "table": parts[3],
                    "details": parts[4],
                    "encrypted_data_present": False
                }

    if current_entry:
        entries.append(current_entry)

    # Write to file
    output_file = args.output or "audit_export.json"

    with open(output_file, 'w') as f:
        json.dump(entries, f, indent=2)

    print(f"✓ Exported {len(entries)} entries to {output_file}")
    return 0


def print_entry(lines, encrypted_data, security, show_encrypted):
    """Print a single audit log entry."""
    if not lines:
        return

    print(lines[0])

    if encrypted_data and show_encrypted:
        try:
            decrypted = security.decrypt_data(encrypted_data)
            data = json.loads(decrypted)
            print(f"  Decrypted Data: {json.dumps(data, indent=4)}")
        except Exception as e:
            print(f"  Decryption Error: {str(e)}")

    print()


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="RepairManager Audit Log Decryption Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s decrypt -k YOUR_KEY_HERE                  Decrypt all logs
  %(prog)s verify                                    Verify log integrity
  %(prog)s export -k YOUR_KEY_HERE -o export.json   Export to JSON
        """
    )

    parser.add_argument(
        "--database-dir", "-d",
        default=".",
        help="Database directory (default: current directory)"
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Decrypt command
    decrypt_parser = subparsers.add_parser('decrypt', help='Decrypt audit logs')
    decrypt_parser.add_argument(
        '--key', '-k',
        help='Master key for decryption (256-bit hex)'
    )
    decrypt_parser.add_argument(
        '--show-encrypted', '-e',
        action='store_true',
        help='Show decrypted raw data'
    )

    # Verify command
    verify_parser = subparsers.add_parser('verify', help='Verify audit log integrity')

    # Export command
    export_parser = subparsers.add_parser('export', help='Export audit logs to JSON')
    export_parser.add_argument(
        '--key', '-k',
        help='Master key for decryption'
    )
    export_parser.add_argument(
        '--output', '-o',
        help='Output file (default: audit_export.json)'
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    if args.command == 'decrypt':
        return decrypt_command(args)
    elif args.command == 'verify':
        return verify_command(args)
    elif args.command == 'export':
        return export_command(args)

    return 1


if __name__ == "__main__":
    sys.exit(main())
