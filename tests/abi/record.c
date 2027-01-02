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

/* Unlike a shifted Record, this wire format has no internal padding. */
#pragma pack(push, 1)
typedef struct {
    uint8_t tag;
    int64_t key;
    int32_t count;
} Packed;
#pragma pack(pop)

_Static_assert(sizeof(Packed) == 13 && _Alignof(Packed) == 1, "packed wire layout");

int32_t abiPacked(int64_t address) {
    Packed value;
    void *bytes = (void *)(uintptr_t)address;
    memcpy(&value, bytes, sizeof value);
    if (value.tag != 0xA5 || value.key != INT64_MIN || value.count != INT32_MAX) return 0;
    value.key = INT64_MAX;
    value.count = INT32_MIN;
    memcpy(bytes, &value, sizeof value);
    return 1;
}
