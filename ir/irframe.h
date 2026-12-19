/* The parts of the infrared bridge that need no hardware (tested by tests/test_irframe.py). */
#ifndef OVERDRIVE_IRFRAME_H
#define OVERDRIVE_IRFRAME_H

#include <stddef.h>
#include <stdint.h>

#define IR_WIDTH 640
#define IR_HEIGHT 480
#define IR_STRIDE 832 /* bytes of one line of the CIO2's packed format at 640 pixels */

/* Exposure in lines and analog gain of the sensor. The LED pulse lasts 280 lines, so a longer exposure would only add
 * room light; the gain does the rest, and the exposure shrinks only when even the lowest gain is too much (sunlight). */
#define IR_EXPOSURE_MIN 20
#define IR_EXPOSURE_MAX 300
#define IR_GAIN_MIN 16
#define IR_GAIN_MAX 1023
#define IR_TARGET 90 /* mean 8-bit level wanted in the middle of the picture */
#define IR_BLACK 4

/* IPU3 packed 10-bit greyscale ("ip3y"): 25 pixels, little endian, in every 32 bytes. Keeps the 8 high bits. */
static inline void ir_unpack(const uint8_t *src, uint8_t *dst)
{
    for (int y = 0; y < IR_HEIGHT; y++) {
        const uint8_t *line = src + (size_t)y * IR_STRIDE;
        uint8_t *out = dst + (size_t)y * IR_WIDTH;
        for (int x = 0; x < IR_WIDTH; x++) {
            int bit = (x % 25) * 10;
            const uint8_t *p = line + (x / 25) * 32 + bit / 8;
            unsigned v = ((unsigned)p[0] | (unsigned)p[1] << 8) >> (bit % 8);
            out[x] = (uint8_t)((v & 0x3ff) >> 2);
        }
    }
}

/* Mean level of the middle of the picture, where a face is. */
static inline int ir_meter(const uint8_t *img)
{
    unsigned long sum = 0, n = 0;
    for (int y = IR_HEIGHT / 4; y < IR_HEIGHT * 3 / 4; y += 4)
        for (int x = IR_WIDTH / 4; x < IR_WIDTH * 3 / 4; x += 4, n++)
            sum += img[y * IR_WIDTH + x];
    return (int)(sum / n);
}

/* Next exposure and gain for the measured mean. Returns 0 when they are good as they are. */
static inline int ir_auto(int mean, int *exposure, int *gain)
{
    if (mean >= IR_TARGET * 85 / 100 && mean <= IR_TARGET * 115 / 100)
        return 0;
    int level = mean > IR_BLACK ? mean - IR_BLACK : 1;
    long total = (long)*exposure * *gain;
    long want = total * (IR_TARGET - IR_BLACK) / level;
    if (want > total * 3)
        want = total * 3; /* a black frame must not jump straight to the maximum */
    if (want < total / 3)
        want = total / 3;
    int e = (int)(want / IR_GAIN_MIN);
    if (e > IR_EXPOSURE_MAX)
        e = IR_EXPOSURE_MAX;
    if (e < IR_EXPOSURE_MIN)
        e = IR_EXPOSURE_MIN;
    long g = want / e;
    if (g > IR_GAIN_MAX)
        g = IR_GAIN_MAX;
    if (g < IR_GAIN_MIN)
        g = IR_GAIN_MIN;
    if (e == *exposure && g == *gain)
        return 0;
    *exposure = e;
    *gain = (int)g;
    return 1;
}

#endif
