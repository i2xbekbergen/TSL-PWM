"""Sweep a tunable laser source (TSL) output power and log readings from a power meter (PWM).

Hardware: a GPIB-connected tunable laser source and a USB-connected optical
power meter, both controlled over VISA (pyvisa). Requires NI-VISA (or another
VISA backend such as pyvisa-py) to be installed.
"""

import argparse
import time
from datetime import datetime

import pandas as pd
import pyvisa as pv

DEFAULT_TSL_ADDRESS = 'find this out with `python -m pyvisa info` and look for the GPIB instrument'
DEFAULT_PWM_ADDRESS = 'find this out with `python -m pyvisa info` and look for the USB instrument'
RESET_SETTLE_TIME = 0.5   # seconds to wait after resetting/configuring the TSL
STEP_SETTLE_TIME = 1.0    # seconds to wait after each power change before reading the PWM


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tsl-address', default=DEFAULT_TSL_ADDRESS,
                         help=f'VISA address of the tunable laser source (default: {DEFAULT_TSL_ADDRESS})')
    parser.add_argument('--pwm-address', default=DEFAULT_PWM_ADDRESS,
                         help=f'VISA address of the power meter (default: {DEFAULT_PWM_ADDRESS})')
    parser.add_argument('--start-power', type=float, default=None,
                         help='Initial LD power. Prompted interactively if omitted.')
    parser.add_argument('--stop-power', type=float, default=None,
                         help='Final LD power. Prompted interactively if omitted.')
    parser.add_argument('--iterations', type=int, default=None,
                         help='Number of sweep steps. Prompted interactively if omitted.')
    parser.add_argument('--settle-time', type=float, default=STEP_SETTLE_TIME,
                         help=f'Seconds to wait after each power change before reading the PWM (default: {STEP_SETTLE_TIME})')
    parser.add_argument('--output', default=None,
                         help='Output .xlsx path. Defaults to sweep_results_<timestamp>.xlsx')
    parser.add_argument('--plot', action='store_true',
                         help='Show a scatter plot of input vs. output power after the sweep.')
    return parser.parse_args()


def prompt_float(prompt):
    while True:
        raw = input(prompt).strip()
        try:
            return float(raw)
        except ValueError:
            print('Please enter a numeric value.')


def prompt_int(prompt, min_value=None):
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)
        except ValueError:
            print('Please enter a whole number.')
            continue
        if min_value is not None and value < min_value:
            print(f'Please enter a value >= {min_value}.')
            continue
        return value


def configure_instruments(tsl, pwm):
    pwm.write('power:dc:unit DBM')
    tsl.write('*CLS')          # Status Clear (Clears STBR and SESR.)
    tsl.write('*RST')          # Reset (Aborts the standby command.)

    tsl.write(':WAV:SWE 0')            # Stop the sweep
    tsl.write(':COHC 0')               # Turns OFF the coherence control.
    tsl.write(':POW:SHUT 0')           # Sets Open/ status of the internal shutter
    tsl.write(':TRIG:OUTP 3')          # Sets the timing of the trigger signal output
    tsl.write(':TRIG:INP:EXT 0')       # Disables the external trigger signal input.
    time.sleep(RESET_SETTLE_TIME)


def set_ld_power(tsl, power):
    tsl.write(f':POW {power}')


def get_ld_unit(tsl):
    return 'mW' if tsl.query(':POW:UNIT?').strip()[0] == '1' else 'dBm'


def run_sweep(tsl, pwm, start_power, stop_power, iterations, settle_time):
    step = (stop_power - start_power) / iterations if iterations else 0
    current_power = start_power

    p_in = []
    p_out = []
    for i in range(iterations + 1):
        set_ld_power(tsl, current_power)
        time.sleep(settle_time)

        pwm_reading = float(pwm.query('measure:power?'))
        p_in.append(current_power)
        p_out.append(pwm_reading)
        print(f'At {current_power} set power, powermeter shows {pwm_reading} dBm')

        current_power += step

    return p_in, p_out


def save_results(p_in, p_out, ld_unit, output_path):
    df = pd.DataFrame({
        f'p_in ({ld_unit}, set on TSL)': p_in,
        'p_out (dBm, measured by PWM)': p_out,
    })
    df.to_excel(output_path, index=False)
    print(f'Saved results to {output_path}')


def plot_results(p_in, p_out):
    import matplotlib.pyplot as plt
    plt.scatter(p_in, p_out)
    plt.ylabel('Output Power, dBm')
    plt.xlabel('Input Power')
    plt.show()


def main():
    args = parse_args()

    rm = pv.ResourceManager()
    tsl = None
    pwm = None

    try:
        tsl = rm.open_resource(args.tsl_address)
        pwm = rm.open_resource(args.pwm_address)
        configure_instruments(tsl, pwm)

        start_power = args.start_power
        if start_power is None:
            start_power = prompt_float('Input the initial power of the LD: ')
        set_ld_power(tsl, start_power)
        ld_unit = get_ld_unit(tsl)
        print(f'The power is set to {start_power} {ld_unit}')
        time.sleep(RESET_SETTLE_TIME)

        stop_power = args.stop_power
        if stop_power is None:
            stop_power = prompt_float('Input the final power of the LD: ')

        iterations = args.iterations
        if iterations is None:
            iterations = prompt_int('Input the number of iterations: ', min_value=1)

        p_in, p_out = run_sweep(tsl, pwm, start_power, stop_power, iterations, args.settle_time)

        output_path = args.output or f'sweep_results_{datetime.now():%Y%m%d_%H%M%S}.xlsx'
        save_results(p_in, p_out, ld_unit, output_path)

        if args.plot:
            plot_results(p_in, p_out)
    finally:
        if tsl is not None:
            try:
                tsl.write('*RST')
            finally:
                tsl.close()
        if pwm is not None:
            pwm.close()
        rm.close()


if __name__ == '__main__':
    main()
