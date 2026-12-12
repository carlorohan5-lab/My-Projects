#!/usr/bin/env python3
"""Gluco Band V1: illustrative Beer-Lambert optical simulation.

Run: python image.py
Help: python image.py --help
No pip install is needed; this uses only Python's standard library.

All default absorptivities are arbitrary placeholders, not measurements.
Replace them with independently sourced, wavelength-specific values before
interpreting wavelength differences. This is not a medical device.
"""

import argparse
import csv
import math
import random
from pathlib import Path

WAVELENGTHS_NM = (950, 980, 1080, 1250)
SPEED_OF_LIGHT_M_S = 299_792_458


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError('must be a finite number greater than zero')
    return number


def nonnegative(value):
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError('must be a finite nonnegative number')
    return number


def percentile(values, p):
    values = sorted(values)
    position = (len(values) - 1) * p
    lower = int(position)
    upper = min(lower + 1, len(values) - 1)
    return values[lower] + (values[upper] - values[lower]) * (position - lower)


def absorbance(epsilon_l_mol_cm, concentration_mmol_l, length_mm):
    # Concentration mmol/L -> mol/L; path length mm -> cm.
    return epsilon_l_mol_cm * (concentration_mmol_l / 1000) * (length_mm / 10)


def main():
    parser = argparse.ArgumentParser(
        description='Illustrative glucose-only Beer-Lambert sweep; not clinical.')
    parser.add_argument('--concentration', type=positive, default=5.0,
                        help='baseline glucose concentration in mmol/L (default: 5)')
    parser.add_argument('--epsilon', type=nonnegative, nargs=4,
                        default=(0.8, 1.0, 0.6, 0.4), metavar=('E950', 'E980', 'E1080', 'E1250'),
                        help='molar absorptivities in L/(mol cm); illustrative defaults: 0.8 1.0 0.6 0.4')
    parser.add_argument('--min-length', type=positive, default=0.5, help='minimum path length, mm')
    parser.add_argument('--max-length', type=positive, default=2.5, help='maximum path length, mm')
    parser.add_argument('--steps', type=int, default=21, help='number of path lengths (default: 21)')
    parser.add_argument('--samples', type=int, default=500, help='Monte Carlo samples per point (default: 500)')
    parser.add_argument('--concentration-sd', type=nonnegative, default=0.2,
                        help='illustrative concentration standard deviation, mmol/L (default: 0.2)')
    parser.add_argument('--length-sd', type=nonnegative, default=0.05,
                        help='illustrative path-length standard deviation, mm (default: 0.05)')
    parser.add_argument('--seed', type=int, default=42, help='random seed (default: 42)')
    parser.add_argument('--output', default='gluco_band_simulation.csv', help='output CSV filename')
    args = parser.parse_args()
    if args.steps < 2 or args.samples < 2 or args.max_length <= args.min_length:
        parser.error('use at least 2 steps and samples, and max-length greater than min-length')

    rng = random.Random(args.seed)
    rows = []
    for wavelength, epsilon in zip(WAVELENGTHS_NM, args.epsilon):
        for i in range(args.steps):
            length = args.min_length + (args.max_length - args.min_length) * i / (args.steps - 1)
            a = absorbance(epsilon, args.concentration, length)
            draws = []
            for _ in range(args.samples):
                # Independent normal input variation; clip at zero to avoid negative physical inputs.
                c_sample = max(0.0, rng.gauss(args.concentration, args.concentration_sd))
                l_sample = max(0.0, rng.gauss(length, args.length_sd))
                draws.append(absorbance(epsilon, c_sample, l_sample))
            rows.append({
                'wavelength_nm': wavelength,
                'frequency_hz': SPEED_OF_LIGHT_M_S / (wavelength * 1e-9),
                'epsilon_L_per_mol_cm': epsilon,
                'concentration_mmol_per_L': args.concentration,
                'path_length_mm': length,
                'glucose_absorbance': a,
                'transmittance_ideal': 10 ** (-a),
                'dA_d_concentration_per_mmol_L': epsilon * (length / 10) / 1000,
                'dA_d_length_per_mm': epsilon * (args.concentration / 1000) / 10,
                'absorbance_p025': percentile(draws, 0.025),
                'absorbance_p975': percentile(draws, 0.975),
            })
    output = Path(args.output)
    with output.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f'Saved {len(rows)} rows to {output.resolve()}')
    print('Illustrative model only: default coefficients are placeholders, not measurements.')
    if len(set(args.epsilon)) == 1:
        print('Equal coefficients mean equal absorbance at each wavelength.')
    print('Glucose-only Beer-Lambert model; excludes scattering, water and cellular absorption.')
    print('Monte Carlo varies inputs; it does not simulate photon transport.')
    print('No 1.5 mm optimum or 1.8–2.5 mm deviation can be inferred from this model.')


if __name__ == '__main__':
    main()
