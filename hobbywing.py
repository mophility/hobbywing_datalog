import pandas as pd
import ctypes

def read_hobbywing_hw4128sd(path):
    """
    Read a Hobbywing HW4128SD_V1.0 binary log (.dat) into a pandas DataFrame.

    Columns:
        - rpm             (float): motor speed [RPM]
        - throttle        (int)  : raw throttle value [%]
        - voltage         (float): ESC input voltage [V]
        - current         (float): ESC current [A]
        - esc_temp        (float): ESC temperature [°C]
        - motor_temp      (float): motor temperature [°C]

    Notes:
        - Header is 40 bytes: 32-byte ASCII + 8 bytes padding (0x7F)
        - Each frame is 10 bytes; any trailing partial frame is ignored.
        - Current is scaled by 10; RPM is raw * 10.0; voltage is byte2 / 10.0.
    """
    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 50:
        raise ValueError("File too short to be a valid Hobbywing HW4128SD log.")

    header = data[:32]
    # Optional sanity check on header signature:
    if not header.startswith(b"HW4128SD"):
        raise ValueError("Unexpected header, not a HW4128SD_V1.0 file?")

    # Payload starts after 32-byte header + 8 bytes of 0x7F padding
    payload_start = 40
    payload = data[payload_start:]

    frame_rate = 50
    frame_size = 10
    n_full_frames = len(payload) // frame_size
    if n_full_frames == 0:
        raise ValueError("No complete data frames found in file.")

    rows = []

    for i in range(n_full_frames):
        frame = payload[i * frame_size : (i + 1) * frame_size]
        # Each frame is exactly 10 bytes here
        b0, b1, b2, b3, b4, b5, b6, b7, b8, b9 = frame

        # b0    current (/10)
        # b1
        # b2    voltage (/10)
        # b3
        # b4    RPM
        # b5    RPM
        # b6    esc_temp
        # b7    motor_temp
        # b8
        # b9


        # 16-bit little-endian helpers
        # throttle_raw = b8 | (b1 << 8)

        throttle = float(b8 & 0b1111111)
        if ((b1 & 0b10000000) >> 7) == 1:
            throttle = - throttle


        rpm_raw      = b4 | (b5 << 8)
        current_raw  = b0 | ((b1 & 0b1111111) << 8)

        # Decode to physical units
        rpm        = float(rpm_raw) * 10.0              # RPM, checked w/ data19
        voltage    = float(b2) / 10.0                   # Volts, checked w/ data19
        esc_temp   = float(b6)                          # °C, checked w/ data19
        motor_temp = float(b7)                          # °C, checked w/ data19
        # current    = ctypes.c_int16(b8).value / 10.0                   # Amps
        # current    = float(b0) / 10.0                   # Amps
        current    = float(current_raw) / 10.0                   # Amps

        raw = {}
        for ib, b in enumerate([b0, b1, b2, b3, b4, b5, b6, b7, b8, b9]):
            raw[f"b{ib}"] = b

        rows.append({
            "timestamp":    i/frame_rate,
            "rpm":          rpm,
            "throttle":     throttle,
            "voltage":      voltage,
            "current":      current,
            "esc_temp":     esc_temp,
            "motor_temp":   motor_temp,
        } | raw)

    df = pd.DataFrame(rows)
    return df
