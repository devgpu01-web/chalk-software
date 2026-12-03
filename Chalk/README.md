# Chalk - coaching class management (offline Windows edition)

## Build the exe (on your Windows PC, Python 3.12 with "Add to PATH")
1. `setup_windows.bat`  installs packages, creates your key pair ONCE, puts the public key in the app, creates the database setup.
2. Back up `private.key` in two places. Never give it to a client. Never create a new pair.
3. `build.bat`  creates `dist\Chalk\Chalk.exe` and copies CLIENT_GUIDE.txt next to it.
4. Test on your own PC: delete `%LOCALAPPDATA%\Chalk`, open the exe, activate with `python tools\make_license.py YOUR-MACHINE-ID`.
5. Give each client the whole `dist\Chalk` folder. They send their Machine ID, you send back their key.

If you are upgrading an existing project: run `python manage.py makemigrations core` then `python manage.py migrate`
(this version adds Batch.active and Student.joined_on). The exe runs migrations itself on start.

## What the app does
- **Batches and students:** batches with timing and fee, student list, search, archive batches, deactivate students, student profile (fees, attendance, marks).
- **Attendance:** one-tap present/absent, WhatsApp alert to parents of absent students.
- **Fees:** installments, whole-batch or single-student fee plans, partial payments, PDF receipts, WhatsApp reminders and payment confirmations, edit and delete, overdue and due-this-week lists.
- **Marks:** tests per batch, fast keyboard entry, WhatsApp report cards with percentage, batch average and attendance.
- **Notices:** one message to every parent of a batch, one tap per parent.
- **Staff logins and roles:** Owner (everything), Accounts (fees, students), Teacher (attendance, marks). Owner manages logins under "Staff logins".
- **Data:** daily automatic backup, monthly Excel snapshot, Excel download and upload, everything stored on the client PC.
- **Licence:** machine-locked activation key signed with your private key.

## Roles
The first login created on a client PC is the Owner. The Owner adds the rest under Staff logins.

## Production checklist
- [ ] `private.key` backed up in two places and NOT inside dist\Chalk
- [ ] Built with `build.bat` after `setup_windows.bat` (the public key matches your private key)
- [ ] Tested activation on your own PC from a clean `%LOCALAPPDATA%\Chalk`
- [ ] Client: activated, owner login created, institute name and UPI ID saved
- [ ] Client: batches, students (real 10-digit parent numbers) and fee plans added
- [ ] Client: one test receipt and one WhatsApp message checked, then test records deleted
- [ ] Client: shown Data & backup, weekly copy to a pen drive
- [ ] You: noted client name, Machine ID, date and key in your own log
