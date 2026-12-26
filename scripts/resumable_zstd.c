/*
Unpack one long zstd stream in pieces, and be able to go on after the computer was switched off.
A month of Reddit is a single stream, so nobody can start in its middle. But everything the decoder remembers (about 130 MB)
lives here in one block of memory at a fixed address. Now and then that block is written to a file. Later the same program
loads it at the same address and goes on, with the compressed file continued at the byte named in the first line of its output.

Usage: resumable_zstd FOLDER PIECE_BYTES SAVE_EVERY [STATE]      compressed bytes on standard input
Output: "offset N\n", then per piece blocks of (8-byte length, bytes), with length 0 at the end of a piece, and length 2^64-1 at the end
of the file. Pieces end at the end of a line. FOLDER/state_NNNNN = what is needed to begin with piece NNNNN.

Build: see scripts/stream_month.py (needs zstddeclib.c, the single file decoder of zstd 1.5.7; the program must be built with -no-pie, so that all
addresses stay the same)
*/
#define ZSTD_STATIC_LINKING_ONLY
#include "zstddeclib.c"
#include <stdio.h>
#include <stdint.h>
#include <sys/mman.h>
#include <unistd.h>
#include <fcntl.h>

#define BASE ((char *)0x100000000000ULL)
#define SPACE (3ULL << 30)
#define BUF (4u << 20)
typedef struct {
    char magic[16];
    uint64_t used, fetched, piece, in_pos, in_size, out_pos, out_size, last;   /* last: what the decoder said last, 0 = a frame is finished */
    ZSTD_DCtx *d;
    char in[BUF], out[BUF];
} State;
static State *s = (State *)BASE;

static void *take(void *o, size_t n) { (void)o; n = (n + 63) & ~63ULL; if (s->used + n > SPACE) return NULL; void *p = BASE + s->used; s->used += n; return p; }
static void leave(void *o, void *p) { (void)o; (void)p; }
static void die(const char *m) { fprintf(stderr, "resumable_zstd: %s\n", m); exit(1); }
static void all(int fd, const char *p, size_t n) { while (n) { ssize_t k = write(fd, p, n > (1u << 30) ? (1u << 30) : n); if (k <= 0) die("cannot write"); p += k; n -= k; } }
static void block(uint64_t n, const char *p) { all(1, (char *)&n, 8); if (p) all(1, p, n); }

static void save(const char *folder) {
    char a[4096], b[4096];
    snprintf(a, sizeof a, "%s/state_%05llu", folder, (unsigned long long)s->piece);
    snprintf(b, sizeof b, "%s/state.unfinished", folder);
    int fd = open(b, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) die("cannot save the state");
    all(fd, BASE, s->used);
    if (fsync(fd) || close(fd) || rename(b, a)) die("cannot save the state");
}

/* fill the output buffer when it is empty; 0 at the end of the file */
static int fill(void) {
    while (s->out_pos == s->out_size) {
        if (s->in_pos == s->in_size) {
            ssize_t k = read(0, s->in, BUF);
            if (k < 0) die("cannot read");
            if (k == 0) return 0;
            s->fetched += k; s->in_pos = 0; s->in_size = k;
        }
        ZSTD_inBuffer i = {s->in, s->in_size, s->in_pos};
        ZSTD_outBuffer o = {s->out, BUF, 0};
        size_t r = ZSTD_decompressStream(s->d, &o, &i);
        if (ZSTD_isError(r)) die(ZSTD_getErrorName(r));
        s->last = r; s->in_pos = i.pos; s->out_pos = 0; s->out_size = o.pos;
    }
    return 1;
}

int main(int c, char **v) {
    if (c < 4) die("usage: FOLDER PIECE_BYTES SAVE_EVERY [STATE]");
    uint64_t piece = strtoull(v[2], 0, 10), every = strtoull(v[3], 0, 10);
    if (mmap(BASE, SPACE, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE | MAP_FIXED_NOREPLACE, -1, 0) != (void *)BASE) die("no memory at the fixed address");
    if (c > 4) {
        int fd = open(v[4], O_RDONLY); uint64_t n = 0; ssize_t k;
        if (fd < 0) die("cannot open the state");
        while ((k = read(fd, BASE + n, 1u << 26)) > 0) n += k;
        close(fd);
        if (memcmp(s->magic, "resumable zstd1", 16) || n != s->used) die("the state is damaged");
    } else {
        memcpy(s->magic, "resumable zstd1", 16);
        s->used = (sizeof(State) + 63) & ~63ULL; s->last = 1;
        ZSTD_customMem m = {take, leave, NULL};
        if (!(s->d = ZSTD_createDCtx_advanced(m))) die("no decoder");
        ZSTD_DCtx_setParameter(s->d, ZSTD_d_windowLogMax, 31);
    }
    char line[64]; int k = snprintf(line, sizeof line, "offset %llu\n", (unsigned long long)s->fetched);
    all(1, line, k);
    uint64_t began = s->piece;
    for (;;) {
        if (s->piece != began && s->piece % every == 0) save(v[1]);
        uint64_t size = 0; int more = 1;
        while (size < piece && (more = fill())) {
            uint64_t n = s->out_size - s->out_pos;
            block(n, s->out + s->out_pos); s->out_pos += n; size += n;
        }
        while (more && (more = fill())) {      /* finish the line */
            char *p = s->out + s->out_pos, *e = memchr(p, '\n', s->out_size - s->out_pos);
            uint64_t n = e ? (uint64_t)(e - p) + 1 : s->out_size - s->out_pos;
            block(n, p); s->out_pos += n;
            if (e) break;
        }
        s->piece++;
        block(0, NULL);
        if (!more) break;
    }
    block(~0ULL, NULL);
    if (s->last) die("the file ends too early");
    return 0;
}
