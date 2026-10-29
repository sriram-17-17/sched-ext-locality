#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct worker_arg {
    uint64_t iterations;
    volatile double result;
};

static void *worker(void *arg_)
{
    struct worker_arg *arg = arg_;

    uint64_t a = 0x123456789abcdefULL;
    uint64_t b = 0xfedcba987654321ULL;
    uint64_t c = 0xdeadbeef12345678ULL;
    uint64_t d = 0x0123456789abcdefULL;

    for (uint64_t i = 0; i < arg->iterations; i++) {
        a = a * 2862933555777941757ULL + b;
        b ^= (a >> 17);
        c = c * 3202034522624059733ULL + d;
        d ^= (c >> 23);

        a ^= c;
        b += d;
    }

    arg->result = (double)(a ^ b ^ c ^ d);
    return NULL;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s <threads> <iterations>\n", argv[0]);
        return 1;
    }

    int nr_threads = atoi(argv[1]);
    uint64_t iterations = strtoull(argv[2], NULL, 10);

    pthread_t *threads = calloc(nr_threads, sizeof(*threads));
    struct worker_arg *args = calloc(nr_threads, sizeof(*args));

    if (!threads || !args)
        return 1;

    for (int i = 0; i < nr_threads; i++) {
        args[i].iterations = iterations;

        if (pthread_create(&threads[i], NULL, worker, &args[i])) {
            perror("pthread_create");
            return 1;
        }
    }

    for (int i = 0; i < nr_threads; i++)
        pthread_join(threads[i], NULL);

    volatile double checksum = 0;

    for (int i = 0; i < nr_threads; i++)
        checksum += args[i].result;

    printf("checksum=%f\n", checksum);

    free(args);
    free(threads);

    return 0;
}
