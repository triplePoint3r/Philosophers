# Philosophers

## Description

This project is an implementation of the classic **Dining Philosophers Problem** in C, developed as part of the 42 curriculum.

The goal is to explore concurrency and synchronization by simulating multiple philosophers sharing a limited number of resources (forks).

Each philosopher runs in an independent POSIX thread, while each fork is protected by a mutex to control access to shared resources.

The project demonstrates:

- Multithreading using POSIX threads (`pthread`).
- Mutual exclusion using mutexes.
- Shared-state synchronization.
- Resource management and contention.
- Monitoring philosopher states and detecting starvation.
- Coordinating thread execution and termination.

## How It Works

Philosophers sit around a circular table, with one fork between each pair of neighboring philosophers.

Each philosopher repeatedly performs the following actions:

1. **Thinking:** The philosopher waits before attempting to eat.
2. **Taking Forks:** The philosopher acquires both adjacent forks using mutex locks.
3. **Eating:** The philosopher updates their last-meal timestamp and meal counter, then holds both forks for the eating duration.
4. **Sleeping:** After eating, the philosopher releases both forks and sleeps.

A dedicated monitoring routine checks whether any philosopher has exceeded the allowed time without eating.

The simulation terminates when:

- A philosopher dies because their time to live expires.
- Every philosopher reaches the required meal count, if the optional limit is provided.

## Implementation Details

| Component | Description |
|---|---|
| POSIX Threads | Each philosopher is represented by a separate thread. |
| Fork Mutexes | Each fork is protected by a `pthread_mutex_t`. |
| Meal Mutex | Protects each philosopher's meal-related data. |
| Print Mutex | Synchronizes console output. |
| Monitoring | Checks starvation and meal completion. |
| Time Management | Uses `gettimeofday()` for millisecond timestamps. |

To reduce resource contention, philosophers use different fork acquisition orders based on their IDs:

- Odd-numbered philosophers acquire the left fork first.
- Even-numbered philosophers acquire the right fork first.

The implementation also handles the special case of a single philosopher.

## Visualization

The project includes a Python-based desktop visualizer built with **Tkinter**.

It launches the actual `philo` executable, reads its real-time output, and translates simulation events into a graphical representation.

### Features

- Circular dining table with animated philosophers.
- Visual representation of each philosopher's state.
- Animated forks showing resource acquisition and release.
- Hunger indicators displaying the time elapsed since the last meal.
- Live simulation timer.
- Meal counters and activity statistics.
- Real-time event log.
- Pause, resume, and restart controls.

The visualizer uses Python's standard library and does not require a separate simulation engine. The C executable remains the source of truth for all philosopher states and events.

### Requirements

Install Tkinter if it is not already available:

```bash
sudo apt update
sudo apt install python3-tk
```

### Running the Visualizer

First, compile the project:

```bash
make
```

Run the visualizer:

```bash
python3 philo_table.py ./philo 5 800 200 200
```

With an optional meal limit:

```bash
python3 philo_table.py ./philo 5 800 200 200 7
```

### Controls

| Key / Button | Action |
|---|---|
| Space | Pause / Resume visualization |
| R | Restart the simulation |
| Esc | Quit |
| Pause | Pause / Resume |
| Restart | Restart the C executable |
| Quit | Close the visualizer |

## Instructions

### Requirements

- Linux or a compatible POSIX environment.
- C compiler (such as `cc` or `gcc`).
- POSIX Threads support.
- GNU Make.

### Compilation

Navigate to the `philo/` directory and compile the project:

```bash
make
```

### Usage

```bash
./philo number_of_philosophers time_to_die time_to_eat time_to_sleep [number_of_times_each_philosopher_must_eat]
```

### Arguments

| Argument | Description |
|---|---|
| `number_of_philosophers` | Number of philosophers and forks. |
| `time_to_die` | Maximum time in milliseconds a philosopher can survive without eating. |
| `time_to_eat` | Time in milliseconds required for eating. |
| `time_to_sleep` | Time in milliseconds spent sleeping. |
| `number_of_times_each_philosopher_must_eat` | Optional meal count required for every philosopher before the simulation stops. |

### Examples

Run the simulation with five philosophers:

```bash
./philo 5 800 200 200
```

Run the simulation with a maximum of seven meals per philosopher:

```bash
./philo 5 800 200 200 7
```

## Project Structure

```text
philo/
├── header.h
├── main.c
├── validate_arg.c
├── utils.c
├── helpers.c
├── init_philo.c
├── routine.c
├── monitor.c
├── philo_table.py
└── Makefile
```

## Resources

- [POSIX Threads (pthreads) Documentation](https://man7.org/linux/man-pages/man7/pthreads.7.html)
- `pthread_create`, `pthread_join`, `pthread_mutex_lock`, and `pthread_mutex_unlock` manual pages.
- `gettimeofday` and `usleep` manual pages.
- **Book:** Operating System Concepts, 10th Edition.