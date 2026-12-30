/*
 * lzma1_noeos - write a known-size LZMA1-alone stream with no EOPM.
 *
 * The EntryNav1 EVFS container stores a 13-byte .lzma header (known
 * uncompressed size) followed by a raw LZMA1 stream without an end marker.
 * Python's lzma module emits an end marker for FORMAT_ALONE and for the
 * supported raw filters. liblzma's LZMA1EXT filter can omit it.
 *
 * This helper writes:
 *   properties = 0x5d (lc=3, lp=0, pb=2)
 *   dictionary = 8 MiB
 *   uncompressed size = input file size (little-endian, 64-bit)
 *   raw LZMA1 payload without an end-of-payload marker
 *
 * Build (Linux):       cc -O2 -o lzma1_noeos lzma1_noeos.c -llzma
 * Build (macOS arm64): cc -O2 -I/opt/homebrew/include -L/opt/homebrew/lib \
 *                         -o lzma1_noeos lzma1_noeos.c -llzma
 *
 * Usage: lzma1_noeos INPUT OUTPUT [PRESET]
 */
#include <lzma.h>

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static void fail(const char *what, lzma_ret ret)
{
    fprintf(stderr, "%s failed (liblzma return %d)\n", what, (int)ret);
    exit(1);
}

int main(int argc, char **argv)
{
    if (argc < 3 || argc > 4) {
        fprintf(stderr, "usage: %s INPUT OUTPUT [PRESET]\n", argv[0]);
        return 2;
    }

    uint32_t preset = argc == 4 ? (uint32_t)strtoul(argv[3], NULL, 10) : 6;
    FILE *input = fopen(argv[1], "rb");
    if (input == NULL) {
        perror("input");
        return 2;
    }
    if (fseek(input, 0, SEEK_END) != 0) {
        perror("input seek");
        return 2;
    }
    long long input_size = ftell(input);
    if (input_size < 0) {
        perror("input size");
        return 2;
    }
    rewind(input);

    FILE *output = fopen(argv[2], "wb");
    if (output == NULL) {
        perror("output");
        return 2;
    }

    const uint32_t dict_size = 8u << 20;
    uint8_t header[13];
    header[0] = 0x5d; /* lc=3, lp=0, pb=2 */
    for (int i = 0; i < 4; i++) {
        header[1 + i] = (uint8_t)(dict_size >> (8 * i));
    }
    for (int i = 0; i < 8; i++) {
        header[5 + i] = (uint8_t)((uint64_t)input_size >> (8 * i));
    }
    if (fwrite(header, 1, sizeof(header), output) != sizeof(header)) {
        perror("header");
        return 2;
    }

    lzma_options_lzma options;
    if (lzma_lzma_preset(&options, preset)) {
        fprintf(stderr, "unsupported preset %u\n", preset);
        return 2;
    }
    options.dict_size = dict_size;
    options.lc = 3;
    options.lp = 0;
    options.pb = 2;
    options.ext_flags = 0; /* no end-of-payload marker */

    lzma_filter filters[] = {
        {LZMA_FILTER_LZMA1EXT, &options},
        {LZMA_VLI_UNKNOWN, NULL},
    };
    lzma_stream stream = LZMA_STREAM_INIT;
    lzma_ret ret = lzma_raw_encoder(&stream, filters);
    if (ret != LZMA_OK) {
        fail("lzma_raw_encoder", ret);
    }

    uint8_t inbuf[1 << 20];
    uint8_t outbuf[1 << 20];
    for (;;) {
        size_t got = fread(inbuf, 1, sizeof(inbuf), input);
        if (ferror(input)) {
            perror("input read");
            return 2;
        }
        lzma_action action = feof(input) ? LZMA_FINISH : LZMA_RUN;
        stream.next_in = inbuf;
        stream.avail_in = got;

        do {
            stream.next_out = outbuf;
            stream.avail_out = sizeof(outbuf);
            ret = lzma_code(&stream, action);
            if (ret != LZMA_OK && ret != LZMA_STREAM_END) {
                fail("lzma_code", ret);
            }
            size_t produced = sizeof(outbuf) - stream.avail_out;
            if (produced > 0
                    && fwrite(outbuf, 1, produced, output) != produced) {
                perror("output write");
                return 2;
            }
        } while (stream.avail_out == 0);

        if (action == LZMA_FINISH) {
            break;
        }
    }

    lzma_end(&stream);
    if (fclose(output) != 0) {
        perror("output close");
        return 2;
    }
    fclose(input);
    return 0;
}
