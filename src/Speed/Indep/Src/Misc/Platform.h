#ifndef MISC_PLATFORM_H
#define MISC_PLATFORM_H

// I just made this up to store declarations for Platform.cpp
// TODO where to put these?

void InitPlatform();
void InitDisplaySystem();
void ServicePlatform();
extern "C" int bDoWithStack(void *function, void *stack_pointer, int arg1, int arg2);
void EnableInterrupts();
#ifdef EA_PLATFORM_WIN32
inline void DVDErrorTask(void *, int) {}
#else
void DVDErrorTask(void *, int); // TODO remove and put where needed
#endif
void FlushCaches();

#endif
