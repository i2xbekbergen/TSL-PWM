# TSL / PWM Power Sweep

Sweeps the output power of a tunable laser source (TSL) over a range and logs
the corresponding readings from an optical power meter (PWM), saving the
results to an Excel file.

## Hardware

- A GPIB-connected tunable laser source (TSL).
- A USB-connected optical power meter.
- [NI-VISA](https://www.ni.com/en/support/downloads/drivers/download.ni-visa.html)
  (or another VISA backend such as `pyvisa-py`) installed on the machine
  running the script.

## Setup

```bash
pip install -r requirements.txt
```

Find your instruments' VISA resource strings:

```python
import pyvisa
print(pyvisa.ResourceManager().list_resources())
```

## Usage

Interactive (prompts for start/stop power and iteration count):

```bash
python tsl_pwm_sweep.py
```

Non-interactive, e.g. for scripted/repeatable runs:

```bash
python tsl_pwm_sweep.py --start-power 0 --stop-power 10 --iterations 20 --output results.xlsx
```

Any of `--start-power`, `--stop-power`, or `--iterations` left unset will
fall back to an interactive prompt. Run `python tsl_pwm_sweep.py --help` for
the full list of options, including `--tsl-address` / `--pwm-address` to
point at different instruments than the defaults, `--settle-time` to adjust
the delay between setting power and reading the meter, and `--plot` to show
a scatter plot of the results after the sweep.

## Output

Results are saved to an `.xlsx` file (`sweep_results_<timestamp>.xlsx` by
default, or the path given with `--output`) with two columns: the power set
on the TSL and the corresponding reading from the power meter in dBm.

## License

MIT - see [LICENSE](LICENSE).
