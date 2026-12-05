/*
 * hidsnoop.c - LD_PRELOAD 拦截 hidraw 的 read/write，记录 DP100 HID 帧
 *
 * 编译: gcc -shared -fPIC -O2 -o hidsnoop.so hidsnoop.c -ldl
 * 用法: DP100_SNOOP_LOG=/path/to/log.bin LD_PRELOAD=/path/to/hidsnoop.so <程序>
 *
 * 输出格式（每行一条记录，二进制长度前缀 + 数据）:
 *   [u32 len][u8 direction 0=W 1=R][u64 timestamp_us][u32 datalen][data...]
 *
 * 只记录 /dev/hidraw* 设备上的 64/65 字节 HID 帧，其他 fd 直接放行。
 * 原始 write/read 通过 syscall 直接调用，避免递归。
 */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <dlfcn.h>
#include <time.h>
#include <sys/syscall.h>
#include <sys/stat.h>
#include <pthread.h>
#include <stdint.h>

static pthread_mutex_t g_lock = PTHREAD_MUTEX_INITIALIZER;
static int g_logfd = -1;
static int g_init = 0;

static void init_once(void) {
    if (g_init) return;
    g_init = 1;
    const char *p = getenv("DP100_SNOOP_LOG");
    if (!p || !*p) p = "/tmp/dp100_hidsnoop.bin";
    /* O_APPEND 便于多进程追加；用 syscall 打开避免拦截 */
    g_logfd = (int)syscall(SYS_openat, AT_FDCWD, p,
                           O_WRONLY | O_CREAT | O_APPEND, 0644);
    if (g_logfd < 0) {
        /* 忽略错误，不干扰宿主程序 */
        g_logfd = -1;
    }
}

/* 判断 fd 是否指向 /dev/hidraw* */
static int is_hidraw_fd(int fd) {
    char path[64], buf[256];
    snprintf(path, sizeof(path), "/proc/self/fd/%d", fd);
    ssize_t n = syscall(SYS_readlink, path, buf, sizeof(buf) - 1);
    if (n <= 0) return 0;
    buf[n] = '\0';
    return strstr(buf, "hidraw") != NULL;
}

static void record(int dir, const void *buf, ssize_t len) {
    if (len <= 0 || len > 4096 || g_logfd < 0) return;
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    uint64_t us = (uint64_t)ts.tv_sec * 1000000ULL + ts.tv_nsec / 1000ULL;
    uint32_t dlen = (uint32_t)len;
    uint8_t d = (uint8_t)dir;

    pthread_mutex_lock(&g_lock);
    /* 记录: magic(4) dir(1) ts(8) len(4) data */
    uint32_t magic = 0x44503130; /* "DP10" */
    syscall(SYS_write, g_logfd, &magic, 4);
    syscall(SYS_write, g_logfd, &d, 1);
    syscall(SYS_write, g_logfd, &us, 8);
    syscall(SYS_write, g_logfd, &dlen, 4);
    syscall(SYS_write, g_logfd, buf, (size_t)len);
    pthread_mutex_unlock(&g_lock);
}

/* 拦截 read */
ssize_t read(int fd, void *buf, size_t count) {
    init_once();
    static ssize_t (*real_read)(int, void *, size_t) = NULL;
    if (!real_read) real_read = dlsym(RTLD_NEXT, "read");
    ssize_t n = real_read(fd, buf, count);
    if (n > 0 && is_hidraw_fd(fd)) record(1, buf, n);
    return n;
}

/* 拦截 write */
ssize_t write(int fd, const void *buf, size_t count) {
    init_once();
    static ssize_t (*real_write)(int, const void *, size_t) = NULL;
    if (!real_write) real_write = dlsym(RTLD_NEXT, "write");
    if (count > 0 && is_hidraw_fd(fd)) record(0, buf, (ssize_t)count);
    return real_write(fd, buf, count);
}

/* 拦截 __read_chk（某些 libc 优化路径） */
ssize_t __read_chk(int fd, void *buf, size_t nbytes, size_t buflen) {
    (void)buflen;
    return read(fd, buf, nbytes);
}
