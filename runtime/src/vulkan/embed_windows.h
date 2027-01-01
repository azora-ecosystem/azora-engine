// Win32 implementation of engine.platform.embed v1 for the SDL game process.
// Offset 112 serializes frame publication with Studio's CPU upload snapshot.
#include <windows.h>
static unsigned char *linkData;
static unsigned char previousPress[2048], previousClick[3];
static double lastWheel[2];
#define LINK_INT(offset) (*(volatile LONG *)(linkData + (offset)))
#define LINK_DOUBLE(offset) (*(volatile double *)(linkData + (offset)))
static void closeGameLink(void) {
    if (!linkData) return;
    LINK_INT(52) = 2;
    UnmapViewOfFile(linkData);
    linkData = NULL;
}
static int openGameLink(const char *path) {
    HANDLE mapping = OpenFileMappingA(FILE_MAP_ALL_ACCESS, FALSE, path);
    if (!mapping) return 0;
    linkData = MapViewOfFile(mapping, FILE_MAP_ALL_ACCESS, 0, 0, 125845504);
    CloseHandle(mapping);
    if (!linkData) return 0;
    if (LINK_INT(0) != 1095389253 || LINK_INT(4) != 1) {
        UnmapViewOfFile(linkData);
        linkData = NULL;
        return 0;
    }
    LINK_INT(52) = 1;
    return 1;
}
static int pollGameLink(uint8_t *state) {
    while (LINK_INT(44) && !LINK_INT(40)) Sleep(8);
    if (LINK_INT(40)) return 0;
    width = LINK_INT(8);
    height = LINK_INT(12);
    width = width < 1 ? 1 : width > 4096 ? 4096 : width;
    height = height < 1 ? 1 : height > 2560 ? 2560 : height;
    int focus = LINK_INT(48);
    for (int i=0; i<2048; ++i) {
        state[i] = focus ? linkData[1024+i] : 0;
        state[2048+i] = focus && previousPress[i]!=linkData[4096+i];
        previousPress[i]=linkData[4096+i];
    }
    for (int i=0; i<3; ++i) {
        state[4096+i]=focus ? linkData[96+i] : 0;
        state[4100+i]=focus && previousClick[i]!=linkData[100+i];
        previousClick[i]=linkData[100+i];
    }
    for (int i=0; i<2; ++i) {
        mouse[i]=LINK_DOUBLE(64+8*i)*LINK_DOUBLE(56);
        double wheel=LINK_DOUBLE(80+8*i);
        *(double*)(state+4104+8*i)=focus ? wheel-lastWheel[i] : 0;
        lastWheel[i]=wheel;
    }
    return 1;
}
int vkGameLinked(void) { return linkData!=NULL; }
void vkPublishGame(const void *pixels, unsigned w, unsigned h) {
    if (!linkData || !w || !h || w>4096 || h>2560) return;
    if (InterlockedCompareExchange(&LINK_INT(112),1,0)) return;
    LONG64 *counter=(LONG64*)(linkData+16);
    unsigned slot=(unsigned)(*counter%3);
    memcpy(linkData+16384+slot*41943040,pixels,(size_t)w*h*4);
    LINK_INT(24)=w;
    LINK_INT(28)=h;
    LINK_INT(32)=w*4;
    LINK_INT(36)=slot;
    InterlockedIncrement64(counter);
    InterlockedExchange(&LINK_INT(112),0);
}
