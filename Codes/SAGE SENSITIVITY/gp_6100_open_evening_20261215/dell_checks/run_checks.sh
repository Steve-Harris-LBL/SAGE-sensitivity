export PYTHONUTF8=1 PYTHONIOENCODING=utf-8; N="SAGE sensitivity/gp_6100_open_evening_20261215"; PY=_env/dv/Scripts/python.exe
$PY "$N/run_open_evening.py" --control-small > "$N/dell_checks/control_small.log" 2>&1 &
$PY "$N/dell_checks/test_limit24_five_modules.py" > "$N/dell_checks/test_limit24.log" 2>&1 &
$PY "$N/dell_checks/static_schedule_check.py" 4 > "$N/dell_checks/static_schedule_check.log" 2>&1 &
wait; tail -n 4 "$N/dell_checks/"*.log
