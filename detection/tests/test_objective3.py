from wls import all_calibrations


def test_honest_day_quiet_after_calibration(net, base, base_ac):
    cals = all_calibrations(net, base, base_ac)
    assert len(cals) == 16
    for key, cal in cals.items():
        assert cal.alarms_after == 0, key
        assert len(cal.j_after) == 48
