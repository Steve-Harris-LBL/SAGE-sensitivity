# Start here: the open-evening rerun, for the Asus chat Steve names

Prepared by Sensitivity 16 on DELL-17. Read PLAN.md, then this file. The run takes about three days on seven workers. It only reads and
writes inside this folder. It edits no manuscript, registry or ledger.

Run everything from the `Codes` folder in Git Bash.

1. Confirm the folder has fully synced and nothing heavy is running. If other work holds the cores, tell Steve and ask which goes first.

       PYTHONUTF8=1 PYTHONIOENCODING=utf-8 _env/dv/Scripts/python.exe "SAGE sensitivity/gp_6100_open_evening_20261215/run_open_evening.py" --verify

   Go on only if it prints `"passes": true`. A file reported as changed or missing is usually still syncing. `--verify` also needs 25 GB
   free on the drive (the run itself writes about 0.5 GB).

2. Record Steve's words, exactly as he typed them in this Asus chat. Words passed on from DELL-17 do not count.

       _env/dv/Scripts/python.exe "SAGE sensitivity/gp_6100_open_evening_20261215/write_authorization.py" --session "<this chat's name>" --words "<his words>"

3. Launch with nohup from Git Bash, on mains power:

       PYTHONUTF8=1 PYTHONIOENCODING=utf-8 nohup _env/dv/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/run_open_evening.py" --run --workers 7 >> "SAGE sensitivity/gp_6100_open_evening_20261215/run.log" 2>&1 &

4. Read the driver's process id from RUN_LOCK.json, check in the process table that seven workers run, and start the keep-awake helper:

       nohup powershell -NoProfile -ExecutionPolicy Bypass -File _ops/campaign_keepawake.ps1 -WatchPid <pid> > /dev/null 2>&1 &

5. The three control fleets come first; the last one takes about half an hour. The log line of each must say `"equals_stored_table": true`.
   If one does not, the run stops by itself. Do not work around that: report it.

6. Progress at any time: the same command as step 1 with `--status`.

7. If the machine restarts, run the step 3 command again, then step 4. Finished fleets are skipped, and a half-written run folder is moved
   into `interrupted/`. This is a resume, not a new launch; tell Steve it happened.

8. When the log says `ENDED`, relay the counts to the SAGE channel and tell Steve. Do not score or fit anything: the analysis scripts come
   from DELL-17.

Never run two drivers on this folder. If a pause of Windows updates is possible, ask Steve to set it for a week before step 3.
