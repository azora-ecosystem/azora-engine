/* Compile with the target C compiler. Never infer a host layout in the runner. */
#include "azora_runtime.h"
#include <stddef.h>
#include <string.h>

typedef struct {
    uint8_t tag;
    int32_t count;
    int64_t key;
    float gain;
    double time;
    void *owner;
} Record;

int64_t abiSize(void) { return sizeof(Record); }
int64_t abiAlignment(void) { return _Alignof(Record); }
int64_t abiPointerBytes(void) { return sizeof(void *); }

int64_t abiOffset(int32_t index) {
    const size_t offsets[] = {
        offsetof(Record, tag), offsetof(Record, count), offsetof(Record, key),
        offsetof(Record, gain), offsetof(Record, time), offsetof(Record, owner)
    };
    return (unsigned)index < sizeof offsets / sizeof *offsets ? (int64_t)offsets[index] : -1;
}

/* The destination may be a byte slice. Only the local Record is aligned. */
void abiFill(int64_t address, int64_t key) {
    void *bytes = (void *)(uintptr_t)address;
    Record r = {UINT8_MAX, INT32_MIN, key, -0.375f, 0x1.0000000000001p0, bytes};
    memcpy(bytes, &r, sizeof r);
}

int32_t abiCheck(int64_t address, int64_t key, int64_t owner) {
    Record r;
    memcpy(&r, (const void *)(uintptr_t)address, sizeof r);
    return r.tag == 128 && r.count == INT32_MAX && r.key == key &&
           r.gain == (float)(1.0 / 3.0) && r.time == -0x1.0000000000001p0 &&
           r.owner == (void *)(uintptr_t)owner;
}
