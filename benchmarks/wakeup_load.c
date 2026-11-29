#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

struct worker {
    uint64_t end_ns;
    uint64_t wakeups;
    uint64_t checksum;
};

static uint64_t now_ns(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + ts.tv_nsec;
}

static void *run_worker(void *arg)
{
    struct worker *w = arg;
    struct timespec pause = { .tv_sec = 0, .tv_nsec = 200000 };
    uint64_t x = 1;

    while (now_ns() < w->end_ns) {
        uint64_t stop = now_ns() + 2000000ULL;

        /* Approximately 2 ms of CPU work. */
        while (now_ns() < stop)
            x = x * 1664525ULL + 1013904223ULL;

        /* Sleep for 0.2 ms, then become runnable again. */
        nanosleep(&pause, NULL);
        w->wakeups++;
    }

    w->checksum = x;
    return NULL;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s <threads> <seconds>\n", argv[0]);
        return 1;
    }

    int n = atoi(argv[1]);
    int seconds = atoi(argv[2]);

    if (n < 1 || n > 256 || seconds < 1 || seconds > 600)
        return 1;

    pthread_t *threads = calloc(n, sizeof(*threads));
    struct worker *workers = calloc(n, sizeof(*workers));
    if (!threads || !workers)
        return 1;

    uint64_t end = now_ns() + (uint64_t)seconds * 1000000000ULL;

    for (int i = 0; i < n; i++) {
        workers[i].end_ns = end;
        if (pthread_create(&threads[i], NULL,
                           run_worker, &workers[i]))
            return 1;
    }

    uint64_t wakeups = 0, checksum = 0;

    for (int i = 0; i < n; i++) {
        pthread_join(threads[i], NULL);
        wakeups += workers[i].wakeups;
        checksum ^= workers[i].checksum;
    }

    printf("threads=%d duration=%d wakeups=%llu checksum=%llu\n",
           n, seconds,
           (unsigned long long)wakeups,
           (unsigned long long)checksum);

    free(workers);
    free(threads);
    return 0;
}
