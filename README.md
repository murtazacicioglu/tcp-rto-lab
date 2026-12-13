# TCP Retransmission Timeout Lab

Two TCP paths can have the same mean round-trip time (RTT) and still produce very different retransmission timeout estimates. This small, deterministic experiment isolates the effect of RTT variability and shows why the one-second minimum matters.

## Reproduce

With Python 3.9+ and no third-party packages, run this from the repository root:

```sh
python run_lab.py
```

The script recreates the [CSV](results.csv) and [SVG](rto.svg) in `results/`. To run the verification tests: `python -m unittest -v`.

![Two synthetic RTT traces and corresponding raw retransmission timeouts. The one-second minimum gives both traces the same effective timeout.](rto.svg)

## Method

Both ordered traces contain eight samples and average exactly 150 ms. The stable trace is `145, 150, 155, 150, 145, 150, 155, 150`; the variable trace is `80, 85, 90, 105, 120, 160, 250, 310`. The comparison uses the same estimator and clock granularity (1 ms) for both traces.

The estimator follows [RFC 6298 §2](https://www.rfc-editor.org/rfc/rfc6298.html#section-2) for valid RTT samples. For the first sample R, initialize SRTT = R and RTTVAR = R / 2. For later samples, first update RTTVAR with weight 1/4 on the absolute difference between R and the **previous** SRTT; then update SRTT with weight 1/8 on R. The raw timeout is SRTT + max(G, 4 × RTTVAR). We report it separately from the timeout with the RFC's recommended minimum of 1 second.

| Trace | Mean RTT | Population RTT standard deviation | Final raw RTO | Final RTO with 1 s minimum |
|---|---:|---:|---:|---:|
| Stable | 150.0 ms | 3.5 ms | 201.5 ms | 1,000.0 ms |
| Variable | 150.0 ms | 80.1 ms | 534.7 ms | 1,000.0 ms |

The variable trace ends with a raw timeout about 2.65 times as large, but all eight post-sample timeouts in both traces become identical with this minimum. This is a controlled contrast between two specific ordered traces, not a claim that variance alone determines RTO; sample order also matters. Try reversing the variable trace and compare its final raw RTO.

### Scope

This is an estimator replay, not a live TCP stack, a packet-loss simulation, or a measurement of real traffic. Every input is a valid synthetic RTT sample. The lab does not model initial timeout before any sample, ambiguously acknowledged retransmissions, exponential backoff, or system-specific timer policies. It makes no claim about observed retransmissions.
