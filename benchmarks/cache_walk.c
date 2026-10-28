#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

struct worker_arg {
    uint64_t *array;
    size_t elems;
    uint64_t iterations;
};

static void *worker(void *arg_)
{
    struct worker_arg *arg = arg_;
    uint64_t sum = 0;

    for (uint64_t r = 0; r < arg->iterations; r++) {
        for (size_t i = 0; i < arg->elems; i += 8)
            sum += arg->array[i];
    }

    return (void *)(uintptr_t)sum;
}

int main(int argc, char **argv)
{
    if (argc != 4) {
        fprintf(stderr,
                "usage: %s <threads> <working_set_mb_per_thread> <iterations>\n",
                argv[0]);
        return 1;
    }

    int nr_threads = atoi(argv[1]);
    size_t mb = strtoull(argv[2], NULL, 10);
    uint64_t iterations = strtoull(argv[3], NULL, 10);

    size_t bytes = mb * 1024ULL * 1024ULL;
    size_t elems = bytes / sizeof(uint64_t);

    pthread_t *threads = calloc(nr_threads, sizeof(*threads));
    struct worker_arg *args = calloc(nr_threads, sizeof(*args));

    if (!threads || !args)
        return 1;

    for (int t = 0; t < nr_threads; t++) {
        args[t].array = aligned_alloc(64, bytes);
        args[t].elems = elems;
        args[t].iterations = iterations;

        if (!args[t].array)
            return 1;

        for (size_t i = 0; i < elems; i++)
            args[t].array[i] = i + t;

        pthread_create(&threads[t], NULL, worker, &args[t]);
    }

    for (int t = 0; t < nr_threads; t++)
        pthread_join(threads[t], NULL);

    return 0;
}
