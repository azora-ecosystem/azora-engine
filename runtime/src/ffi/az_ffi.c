/*
 * Copyright 2026 AzoraLabs
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

/*
 * Azora Engine — FFI plumbing shim.
 *
 * This file contains NO platform logic. The entire platform layer (Cocoa
 * windowing, Metal rendering, CoreText, input) is written in the Azora
 * language (engine/az_objc.az, engine/az_platform_macos.az) and talks to the
 * OS directly through `bridge C` declarations.
 *
 * What lives here is only what a C-ABI FFI cannot express by itself:
 *
 *  1. objc_msgSend trampolines for signatures involving doubles or by-value
 *     structs. On arm64, float/struct arguments travel in v-registers, so
 *     objc_msgSend must be cast to the exact function type at the call site —
 *     that cast is a C-language construct, hence these thin wrappers.
 *     (Integer/pointer-only shapes are called directly from Azora.)
 *
 *  2. Raw-memory helpers (alloc/peek/poke/copy) so Azora can build native
 *     buffers (vertex data, out-parameters) without a C compiler.
 *
 *  3. dlsym access for exported constants (e.g. NSDefaultRunLoopMode).
 *
 *  4. A thread that outlives the call that starts it. An Azora task ends with
 *     the function it was started in, and pthread_create takes a C function.
 */

#ifdef _WIN32
#define _CRT_RAND_S
#else
#include <dlfcn.h>
#endif
#include "../../include/azora_runtime.h"
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>

#ifdef __APPLE__
#include <mach/mach.h>
#include <malloc/malloc.h>
#include <objc/message.h>
#include <objc/runtime.h>
#endif

typedef struct { double a, b, c, d; } AzQuad;   /* CGRect / MTLClearColor */
typedef struct { double x, y; } AzPair;         /* CGPoint / CGSize */

/*
 * Native implementations for the bridge declarations in std.math. Azora
 * preserves the library zone in emitted symbols, so these adapters expose the
 * corresponding C math functions under that stable ABI.
 */
double __std_math_sin(double x)              { return sin(x); }
double __std_math_cos(double x)              { return cos(x); }
double __std_math_tan(double x)              { return tan(x); }
double __std_math_asin(double x)             { return asin(x); }
double __std_math_acos(double x)             { return acos(x); }
double __std_math_atan(double x)             { return atan(x); }
double __std_math_atan2(double y, double x)   { return atan2(y, x); }
double __std_math_sqrt(double x)              { return sqrt(x); }
double __std_math_cbrt(double x)              { return cbrt(x); }
double __std_math_log(double x)               { return log(x); }
double __std_math_log2(double x)              { return log2(x); }
double __std_math_log10(double x)             { return log10(x); }
double __std_math_exp(double x)               { return exp(x); }
double __std_math_exp2(double x)              { return exp2(x); }
double __std_math_hypot(double x, double y)    { return hypot(x, y); }

#ifdef __APPLE__

/* Darwin's aggregate zone statistics can include cached nano slots. The
 * introspection ABI supplies in-use ranges through a C callback instead.
 * The caller must keep other threads quiescent throughout this snapshot. */
typedef struct { int64_t blocks, bytes; } AzLiveHeap;

static void az_count_live(task_t task, void *context, unsigned type,
                          vm_range_t *ranges, unsigned count) {
    (void)task;
    if (!(type & MALLOC_PTR_IN_USE_RANGE_TYPE)) return;
    AzLiveHeap *live = context;
    live->blocks += count;
    for (unsigned i = 0; i < count; ++i) live->bytes += ranges[i].size;
}

int64_t az_live_heap(int64_t bytes_out) {
    vm_address_t *zones = NULL;
    unsigned count = 0;
    task_t task = mach_task_self();
    if (!bytes_out || malloc_get_all_zones(task, NULL, &zones, &count) != KERN_SUCCESS || !count) return -1;
    AzLiveHeap live = {0};
    for (unsigned i = 0; i < count; ++i) {
        malloc_zone_t *zone = (malloc_zone_t *)zones[i];
        if (!zone->introspect || !zone->introspect->enumerator) return -1;
        if (zone->introspect->enumerator(task, &live, MALLOC_PTR_IN_USE_RANGE_TYPE,
                                         zones[i], NULL, az_count_live) != KERN_SUCCESS) return -1;
    }
    memcpy((void *)(uintptr_t)bytes_out, &live.bytes, sizeof live.bytes);
    return live.blocks;
}

/* ── objc_msgSend trampolines (double / struct shapes) ─────────────────── */

double az_send_d0(int64_t obj, int64_t sel) {
    return ((double (*)(id, SEL))objc_msgSend)((id)obj, (SEL)sel);
}

double az_send_float0(int64_t obj, int64_t sel) {
    return (double)((float (*)(id, SEL))objc_msgSend)((id)obj, (SEL)sel);
}

int64_t az_send_float1(int64_t obj, int64_t sel, double a) {
    ((void (*)(id, SEL, float))objc_msgSend)((id)obj, (SEL)sel, (float)a);
    return 0;
}

int64_t az_send_f1(int64_t obj, int64_t sel, double a) {
    return (int64_t)((id (*)(id, SEL, double))objc_msgSend)((id)obj, (SEL)sel, a);
}

int64_t az_send_f2(int64_t obj, int64_t sel, double a, double b) {
    return (int64_t)((id (*)(id, SEL, double, double))objc_msgSend)((id)obj, (SEL)sel, a, b);
}

/* 4-double by-value argument (CGRect, MTLClearColor). */
int64_t az_send_quad(int64_t obj, int64_t sel, double a, double b, double c, double d) {
    AzQuad q = { a, b, c, d };
    return (int64_t)((id (*)(id, SEL, AzQuad))objc_msgSend)((id)obj, (SEL)sel, q);
}

/* CGRect + 3 integer arguments (initWithContentRect:styleMask:backing:defer:). */
int64_t az_send_quad_i3(int64_t obj, int64_t sel,
                        double a, double b, double c, double d,
                        int64_t i1, int64_t i2, int64_t i3) {
    AzQuad q = { a, b, c, d };
    return (int64_t)((id (*)(id, SEL, AzQuad, long, long, long))objc_msgSend)(
        (id)obj, (SEL)sel, q, (long)i1, (long)i2, (long)i3);
}

/* 2-double by-value argument (CGSize/CGPoint, e.g. setDrawableSize:). */
int64_t az_send_pair(int64_t obj, int64_t sel, double x, double y) {
    AzPair p = { x, y };
    return (int64_t)((id (*)(id, SEL, AzPair))objc_msgSend)((id)obj, (SEL)sel, p);
}

/* 4-double by-value return (CGRect: bounds/frame).
 * arm64 returns 4-double HFAs in v0–v3; x86_64 returns 32-byte structs in
 * memory and must dispatch through objc_msgSend_stret. */
#if defined(__x86_64__)
extern void objc_msgSend_stret(void);
#define AZ_MSGSEND_QUADRET ((AzQuad (*)(id, SEL))objc_msgSend_stret)
#else
#define AZ_MSGSEND_QUADRET ((AzQuad (*)(id, SEL))objc_msgSend)
#endif

void az_send_out_quad(int64_t obj, int64_t sel, int64_t out4 /* double[4] */) {
    AzQuad q = AZ_MSGSEND_QUADRET((id)obj, (SEL)sel);
    double* o = (double*)out4;
    o[0] = q.a; o[1] = q.b; o[2] = q.c; o[3] = q.d;
}

/* By-value CGRect return from a C function such as CTLineGetBoundsWithOptions. */
void az_call_out_quad(int64_t address, int64_t object, int64_t options, int64_t out4) {
    AzQuad quad = ((AzQuad (*)(const void*, unsigned long))address)(
        (const void*)object, (unsigned long)options);
    memcpy((void*)out4, &quad, sizeof quad);
}

/* 2-double by-value return (CGPoint/CGSize: mouseLocation…, size). */
void az_send_out_pair(int64_t obj, int64_t sel, int64_t out2 /* double[2] */) {
    AzPair p = ((AzPair (*)(id, SEL))objc_msgSend)((id)obj, (SEL)sel);
    double* o = (double*)out2;
    o[0] = p.x; o[1] = p.y;
}

/* MTLRegion (6 longs, 48 bytes — passed indirectly on arm64) + mip/bytes/rowbytes:
 * replaceRegion:mipmapLevel:withBytes:bytesPerRow:. */
typedef struct { long x, y, z, w, h, d; } AzRegion;
int64_t az_send_region(int64_t obj, int64_t sel,
                       int64_t x, int64_t y, int64_t z,
                       int64_t w, int64_t h, int64_t d,
                       int64_t mip, int64_t bytes, int64_t bytesPerRow) {
    AzRegion r = { (long)x, (long)y, (long)z, (long)w, (long)h, (long)d };
    return (int64_t)((id (*)(id, SEL, AzRegion, long, const void*, long))objc_msgSend)(
        (id)obj, (SEL)sel, r, (long)mip, (const void*)bytes, (long)bytesPerRow);
}

/* setScissorRect: — MTLScissorRect is four NSUIntegers by value, which a
 * C-ABI FFI cannot express, so it is built here and passed as one struct.
 * Metal validates the rectangle against the drawable, so the caller must
 * clamp it: an out-of-bounds scissor aborts the process rather than clipping. */
typedef struct { unsigned long x, y, width, height; } AzScissor;
void az_send_scissor(int64_t obj, int64_t sel,
                     int64_t x, int64_t y, int64_t w, int64_t h) {
    AzScissor r = { (unsigned long)x, (unsigned long)y,
                    (unsigned long)w, (unsigned long)h };
    ((void (*)(id, SEL, AzScissor))objc_msgSend)((id)obj, (SEL)sel, r);
}

/* getBytes:bytesPerRow:fromRegion:mipmapLevel: (texture readback). */
void az_get_region(int64_t obj, int64_t sel,
                   int64_t bytes, int64_t bytesPerRow,
                   int64_t x, int64_t y, int64_t z,
                   int64_t w, int64_t h, int64_t d,
                   int64_t mip) {
    AzRegion r = { (long)x, (long)y, (long)z, (long)w, (long)h, (long)d };
    ((void (*)(id, SEL, void*, long, AzRegion, long))objc_msgSend)(
        (id)obj, (SEL)sel, (void*)bytes, (long)bytesPerRow, r, (long)mip);
}

#endif /* __APPLE__ */

#if defined(__GLIBC__)
#include <malloc.h>
#if __GLIBC_PREREQ(2, 33)
#define AZ_HAS_MALLINFO2 1
#endif
#endif

#ifndef __APPLE__
int64_t az_live_heap(int64_t bytes_out) {
#ifdef AZ_HAS_MALLINFO2
    if (!bytes_out) return -1;
    struct mallinfo2 info = mallinfo2();
    int64_t bytes = (int64_t)info.uordblks;
    memcpy((void *)(uintptr_t)bytes_out, &bytes, sizeof bytes);
    return (int64_t)info.ordblks;
#else
    (void)bytes_out;
    return -1;
#endif
}
#endif

/* ── Raw memory ────────────────────────────────────────────────────────── */

_Static_assert(sizeof(uintptr_t) <= sizeof(int64_t), "Engine address handle too narrow");
_Static_assert(sizeof(float) == 4 && sizeof(double) == 8, "Engine scalar sizes");

int64_t az_alloc(int64_t n) {
    if (n < 0 || (uint64_t)n > SIZE_MAX) return 0;
    return (int64_t)(uintptr_t)calloc(1, (size_t)n);
}

void az_free(int64_t p) { free((void *)(uintptr_t)p); }

void az_copy(int64_t dst, int64_t src, int64_t n) {
    if (n <= 0 || (uint64_t)n > SIZE_MAX) return;
    memmove((void *)(uintptr_t)dst, (const void *)(uintptr_t)src, (size_t)n);
}

/* Offsets are bytes, including in packed assets. A typed dereference would
 * require alignment and a compatible effective type even on tolerant CPUs. */
static unsigned char *az_bytes(int64_t p, int64_t off) {
    return (unsigned char *)(uintptr_t)p + off;
}

int64_t az_peek64(int64_t p, int64_t off) {
    int64_t value;
    memcpy(&value, az_bytes(p, off), sizeof value);
    return value;
}
int32_t az_peek32(int64_t p, int64_t off) {
    int32_t value;
    memcpy(&value, az_bytes(p, off), sizeof value);
    return value;
}
int32_t az_peek8(int64_t p, int64_t off) { return *az_bytes(p, off); }
double az_peek_f32(int64_t p, int64_t off) {
    float value;
    memcpy(&value, az_bytes(p, off), sizeof value);
    return value;
}
double az_peek_f64(int64_t p, int64_t off) {
    double value;
    memcpy(&value, az_bytes(p, off), sizeof value);
    return value;
}

void az_poke64(int64_t p, int64_t off, int64_t v) {
    memcpy(az_bytes(p, off), &v, sizeof v);
}
void az_poke32(int64_t p, int64_t off, int32_t v) {
    memcpy(az_bytes(p, off), &v, sizeof v);
}
void az_poke8(int64_t p, int64_t off, int32_t v) { *az_bytes(p, off) = (uint8_t)v; }
void az_poke_f32(int64_t p, int64_t off, double v) {
    float value = (float)v;
    memcpy(az_bytes(p, off), &value, sizeof value);
}
void az_poke_f64(int64_t p, int64_t off, double v) {
    memcpy(az_bytes(p, off), &v, sizeof v);
}

/* Convert the validated PGM payload in one pass without crossing the ABI per sample. */
int32_t az_unpack_height_samples(int64_t output, int64_t input, int32_t count, int32_t peak) {
    const uint8_t *source = (const uint8_t *)input;
    double *samples = (double *)output;
    const double scale = 1.0 / peak;
    if (peak < 256) {
        for (int32_t i = 0; i < count; ++i) {
            if (source[i] > peak) return 0;
            samples[i] = source[i] * scale - 0.5;
        }
    } else {
        for (int32_t i = 0; i < count; ++i) {
            const int32_t value = (source[2 * i] << 8) | source[2 * i + 1];
            if (value > peak) return 0;
            samples[i] = value * scale - 0.5;
        }
    }
    return 1;
}

/* A NUL-terminated byte run inside a raw block, read as an Azora String. The
 * String aliases the block: it is valid until the block is rewritten. */
const char* az_cstring(int64_t p, int64_t off) { return (const char *)az_bytes(p, off); }

/* ── Process-wide close request ────────────────────────────────────────── */
/*
 * Azora has no mutable global: a top-level `var` is rejected as unsafe to
 * share, and `fin` is deeply immutable, so its contents cannot stand in for
 * one either. That is a deliberate language rule, not a gap to work around
 * in Azora source — which makes this one bit exactly the kind of thing that
 * belongs here, alongside the other constructs the language cannot express.
 *
 * It is one bit, written from any thread and read by the frame loop, so it is
 * atomic with relaxed ordering: the loop only needs to observe the request
 * eventually, and nothing else is published through it.
 */
static _Atomic int az_close_requested = 0;

void    az_request_exit(void)   { __c11_atomic_store(&az_close_requested, 1, __ATOMIC_RELAXED); }
int64_t az_exit_requested(void) { return __c11_atomic_load(&az_close_requested, __ATOMIC_RELAXED); }

/* ── Text cache ────────────────────────────────────────────────────────── */
/*
 * Rasterising a string is the most expensive thing a frame does: a CoreText
 * line, a bitmap and a GPU texture. Interface text rarely changes between
 * frames, so each (font, pixel size, text) is rasterised once and its texture
 * kept until it goes unused for a while. The table holds opaque handles only;
 * creating and releasing textures stays in Azora with the rest of the
 * platform layer. Like the close request, this is process state the language
 * deliberately cannot hold in a global, which is why it lives here.
 */
#define AZ_TEXT_BUCKETS 4096
typedef struct AzTextEntry {
    struct AzTextEntry* next;
    char* key;
    int64_t texture;
    double width, ascent, descent;
    int64_t frame;
} AzTextEntry;
static AzTextEntry* az_text_buckets[AZ_TEXT_BUCKETS];
static AzTextEntry* az_text_hit;
static int64_t az_text_frame;
static char* az_text_scratch;
static size_t az_text_scratch_size;

static const char* az_text_key(const char* font, double size, const char* text, uint64_t* hash) {
    size_t need = strlen(font) + strlen(text) + 40;
    if (need > az_text_scratch_size) {
        char* grown = realloc(az_text_scratch, need);
        if (!grown) return NULL;
        az_text_scratch = grown;
        az_text_scratch_size = need;
    }
    snprintf(az_text_scratch, az_text_scratch_size, "%s\x1f%.3f\x1f%s", font, size, text);
    uint64_t h = 1469598103934665603ull;
    for (const unsigned char* c = (const unsigned char*)az_text_scratch; *c; c++) { h ^= *c; h *= 1099511628211ull; }
    *hash = h;
    return az_text_scratch;
}

/* 1 when the entry exists (and is now the current hit), else 0. */
int64_t az_text_cache_find(const char* font, double size, const char* text) {
    uint64_t hash;
    const char* key = az_text_key(font, size, text, &hash);
    if (!key) return 0;
    for (AzTextEntry* e = az_text_buckets[hash % AZ_TEXT_BUCKETS]; e; e = e->next) {
        if (strcmp(e->key, key) == 0) { e->frame = az_text_frame; az_text_hit = e; return 1; }
    }
    return 0;
}
int64_t az_text_cache_texture(void) { return az_text_hit ? az_text_hit->texture : 0; }
double  az_text_cache_width(void)   { return az_text_hit ? az_text_hit->width : 0.0; }
double  az_text_cache_ascent(void)  { return az_text_hit ? az_text_hit->ascent : 0.0; }
double  az_text_cache_descent(void) { return az_text_hit ? az_text_hit->descent : 0.0; }

/* Records metrics, and a texture when one exists (0 for a measurement only).
 * An existing entry keeps its texture unless a new one is given. */
void az_text_cache_store(const char* font, double size, const char* text,
                         int64_t texture, double width, double ascent, double descent) {
    if (az_text_cache_find(font, size, text)) {
        if (texture) az_text_hit->texture = texture;
        az_text_hit->width = width; az_text_hit->ascent = ascent; az_text_hit->descent = descent;
        return;
    }
    uint64_t hash;
    const char* key = az_text_key(font, size, text, &hash);
    AzTextEntry* e = key ? calloc(1, sizeof(AzTextEntry)) : NULL;
    if (!e) return;
    e->key = strdup(key);
    if (!e->key) { free(e); return; }
    e->texture = texture; e->width = width; e->ascent = ascent; e->descent = descent;
    e->frame = az_text_frame;
    e->next = az_text_buckets[hash % AZ_TEXT_BUCKETS];
    az_text_buckets[hash % AZ_TEXT_BUCKETS] = e;
    az_text_hit = e;
}

/* Starts a frame: entries touched from here on count as used by it. */
void az_text_cache_advance(void) { az_text_frame++; }

/* Removes one entry unused for more than [age] frames and answers its texture
 * (0 when it had none) for the caller to release; -1 when none is that old. */
int64_t az_text_cache_evict(int64_t age) {
    for (int b = 0; b < AZ_TEXT_BUCKETS; b++) {
        for (AzTextEntry** link = &az_text_buckets[b]; *link; link = &(*link)->next) {
            AzTextEntry* e = *link;
            if (az_text_frame - e->frame > age) {
                int64_t texture = e->texture;
                *link = e->next;
                if (az_text_hit == e) az_text_hit = NULL;
                free(e->key);
                free(e);
                return texture;
            }
        }
    }
    return -1;
}

/* ── Threads ───────────────────────────────────────────────────────────── */

#ifndef __EMSCRIPTEN__
/* Work waits in a queue for a thread. A thread that is done waits for more: what it
 * keeps for itself, such as the free blocks of the program's allocator, is there for
 * the next work, where a thread that ended would take it along. */
typedef struct AzWork {
    struct AzWork* next;
    int64_t (*work)(int64_t);
    int64_t given;
} AzWork;

static AzWork* az_work_first;
static AzWork** az_work_last = &az_work_first;
static int az_work_waiting; /* work no thread has taken yet */
static int az_threads_idle; /* threads that wait, those just woken among them */
static int az_threads;      /* all there are */

#ifdef _WIN32
#include <process.h>
#include <windows.h>
static SRWLOCK az_work_lock = SRWLOCK_INIT;
static CONDITION_VARIABLE az_work_came = CONDITION_VARIABLE_INIT;
#define AZ_WORK_LOCK() AcquireSRWLockExclusive(&az_work_lock)
#define AZ_WORK_UNLOCK() ReleaseSRWLockExclusive(&az_work_lock)
#define AZ_WORK_WAIT() SleepConditionVariableSRW(&az_work_came, &az_work_lock, INFINITE, 0)
#define AZ_WORK_WAKE() WakeConditionVariable(&az_work_came)
#else
#include <pthread.h>
static pthread_mutex_t az_work_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t az_work_came = PTHREAD_COND_INITIALIZER;
#define AZ_WORK_LOCK() pthread_mutex_lock(&az_work_lock)
#define AZ_WORK_UNLOCK() pthread_mutex_unlock(&az_work_lock)
#define AZ_WORK_WAIT() pthread_cond_wait(&az_work_came, &az_work_lock)
#define AZ_WORK_WAKE() pthread_cond_signal(&az_work_came)
#endif

static void az_thread_work(void) {
    AZ_WORK_LOCK();
    for (;;) {
        while (!az_work_first) {
            az_threads_idle++;
            AZ_WORK_WAIT();
            az_threads_idle--;
        }
        AzWork* mine = az_work_first;
        az_work_first = mine->next;
        if (!az_work_first) az_work_last = &az_work_first;
        az_work_waiting--;
        AZ_WORK_UNLOCK();
        mine->work(mine->given);
        free(mine);
        AZ_WORK_LOCK();
    }
}

#ifdef _WIN32
static unsigned __stdcall az_thread_run(void* nothing) {
    (void)nothing;
    az_thread_work();
    return 0;
}

static int az_thread_start(void) {
    uintptr_t handle = _beginthreadex(NULL, 0, az_thread_run, NULL, 0, NULL);
    if (handle) CloseHandle((HANDLE)handle);
    return handle != 0;
}
#else
static void* az_thread_run(void* nothing) {
    (void)nothing;
    az_thread_work();
    return NULL;
}

static int az_thread_start(void) {
    pthread_t handle;
    if (pthread_create(&handle, NULL, az_thread_run, NULL) != 0) return 0;
    pthread_detach(handle);
    return 1;
}
#endif

int32_t azThread(int64_t (*work)(int64_t), int64_t given) {
    AzWork* more = malloc(sizeof *more);
    if (!more) return 0;
    *more = (AzWork){NULL, work, given};
    int32_t taken = 1;
    AZ_WORK_LOCK();
    /* A thread for every work that no waiting one can take. The new one cannot look before this is done. */
    if (az_work_waiting < az_threads_idle) AZ_WORK_WAKE();
    else if (az_thread_start()) az_threads++;
    else taken = az_threads > 0;
    if (taken) {
        *az_work_last = more;
        az_work_last = &more->next;
        az_work_waiting++;
    }
    AZ_WORK_UNLOCK();
    if (!taken) free(more);
    return taken;
}
#endif

/* ── Exported symbols / constants ──────────────────────────────────────── */

#ifndef _WIN32
int64_t az_sym(const char* name) { return (int64_t)dlsym(RTLD_DEFAULT, name); }
#else
#include <windows.h>
#include <io.h>
#include <direct.h>
// Several portable game templates import this BSD function directly.
uint32_t arc4random_uniform(uint32_t bound) {
    if (bound < 2) return 0;
    const uint32_t threshold = (0u - bound) % bound;
    unsigned int sample;
    do {
        if (rand_s(&sample) != 0) abort();
    } while (sample < threshold);
    return sample % bound;
}

// Azora files use 64-bit offsets. The Windows CRT's long remains 32-bit.
int64_t az_ftell(FILE *file) { return _ftelli64(file); }
int az_fseek(FILE *file, int64_t offset, int mode) { return _fseeki64(file, offset, mode); }
int az_mkdir(const char *path, int mode) { (void)mode; return _mkdir(path); }
int64_t mmap(int64_t address, int64_t length, int protection, int flags, int fd, int64_t offset) {
    if (address || offset || protection != 1 || flags != 2) return -1;
    HANDLE map = CreateFileMappingW((HANDLE)_get_osfhandle(fd), NULL, PAGE_READONLY, 0, 0, NULL);
    if (!map) return -1;
    void *view = MapViewOfFile(map, FILE_MAP_READ, 0, 0, (SIZE_T)length);
    CloseHandle(map);
    return view ? (int64_t)view : -1;
}
int munmap(int64_t data, int64_t length) { (void)length; return UnmapViewOfFile((void*)data) ? 0 : -1; }
#endif
