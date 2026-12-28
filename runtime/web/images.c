// The same decoded RGBA8 layout as native. Text uses browser font metrics.
#include <stdint.h>
#include <stdlib.h>
#define STBI_ONLY_PNG
#define STBI_ONLY_JPEG
#define STB_IMAGE_IMPLEMENTATION
#include "../vendor/stb/stb_image.h"

int64_t imageBitmap(const char *path, int64_t metrics) {
    int w, h, channels;
    void *pixels = stbi_load(path, &w, &h, &channels, 4);
    if (!pixels) return 0;
    ((int64_t *)metrics)[0] = w;
    ((int64_t *)metrics)[1] = h;
    return (int64_t)pixels;
}

int64_t bitmapBytes(int64_t bitmap) { return bitmap; }
void dropBitmap(int64_t bitmap) { free((void *)bitmap); }
