/* Surface Go infrared camera for face authentication (Gaze).
 *
 * Gaze opens ordinary V4L2 nodes; the Go's infrared sensor (ov7251) delivers an IPU3 packed format through a media
 * controller graph, and its LED needs two chips programmed. This root service owns all of that: it feeds two v4l2loopback
 * nodes and runs the sensor and the LED only while somebody streams from one of them:
 *   /dev/video42 "Surface IR Face Unlock": Gaze's, root and the video group only;
 *   /dev/video43 "Surface IR Camera": everybody's, for any app (the cameras' PipeWire instance lists it).
 * The LED flashes whenever the sensor runs: it is also the sign that the infrared camera is on.
 *
 * LED (measured on the tablet, 2026-12-07, team/KNOWLEDGE.md "Face unlock"): channel 2 of the flash driver of the
 * TPS68470 camera PMIC, in flash mode, triggered by the sensor's strobe output. The PMIC cuts every pulse at 37 ms by
 * itself, so the LED cannot stay lit if this program dies.
 *
 * Gaze accepts its node because of the marker below (root-owned, naming the physical source) and because nobody but root
 * and the video group can write to it: this program removes the seat user's ACL from that node. Anybody can write into the
 * apps' node, which is why Gaze never reads it.
 *
 * At every start of the sensor one frame is taken before the LED is programmed and one after, and both levels go to the
 * journal and to STATE (read by `overdrivectl face`): "dark" means the LED was programmed but lit nothing.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <glob.h>
#include <grp.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/inotify.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/xattr.h>
#include <time.h>
#include <unistd.h>

#include <linux/i2c-dev.h>
#include <linux/media-bus-format.h>
#include <linux/media.h>
#include <linux/v4l2-subdev.h>
#include <linux/videodev2.h>

#include "irframe.h"

#define SINK_NODE "/dev/video42"
#define SINK_NAME "Surface IR Face Unlock"
#define APP_NODE "/dev/video43"
#define APP_NAME "Surface IR Camera"
#define MARKER "/run/surface_ir_bridge_dev"
#define STATE "/run/overdrive-irbridge.json"
#define SENSOR_I2C "/sys/bus/i2c/devices/i2c-INT347E:00"
#define PMIC_I2C "/sys/bus/i2c/devices/i2c-INT3472:05"
#define SENSOR_ADDR 0x60
#define PMIC_ADDR 0x4d
#define PMIC_REVID 0x21
/* the white light by the front camera: the kernel lights it while the front camera streams; this program while the infrared
 * one does, so that every camera use shows (owner, 2026-12-08). The two cameras never stream together. */
#define PRIVACY_LED "/sys/class/leds/INT33BE_00::privacy_led/brightness"
#define PRIVACY_HOLD_S 2.5
#define LED_CURRENT 9        /* 292 mA, in 32.5 mA steps; 6 (195 mA) looked dimmer than under Windows (owner, 2026-12-08). The
                                LED's own rating is not known: raise in small steps only */
#define PULSE_LINES 0x0118
#define BUFFERS 4
#define SINK_BUFFERS 2       /* must match max_buffers of the module (overdrive-irbridge.service) */
#define MAX_STREAM_SECONDS 120 /* for Gaze's node alone: a reader that never stops; apps may stream as long as they like */
#define STALL_MS 3000
#define DARK_FRAME 3           /* measured without the LED, which is then programmed */
#define LIT_FRAME 6            /* measured with it (the strobe starts at the next frame) */
#define LED_MIN_GAIN 8         /* levels the LED must add to count as lit */

/* from v4l2loopback.c: sent when a reader starts or stops streaming */
#define EVENT_CLIENT_USAGE (V4L2_EVENT_PRIVATE_START + 0x08E00000 + 1)

static volatile sig_atomic_t quit;

static void on_signal(int sig)
{
    (void)sig;
    quit = 1;
}

static void say(const char *what)
{
    fprintf(stderr, "irbridge: %s\n", what);
}

static void sys_say(const char *what)
{
    fprintf(stderr, "irbridge: %s: %s\n", what, strerror(errno));
}

static int xioctl(int fd, unsigned long request, void *arg)
{
    int r;
    do
        r = ioctl(fd, request, arg);
    while (r == -1 && errno == EINTR);
    return r;
}

static double now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

/* ---- I2C: the sensor's strobe and the PMIC's LED driver ---- */

static int i2c_open(const char *device, int address)
{
    char resolved[PATH_MAX], path[PATH_MAX];
    if (!realpath(device, resolved))
        return -1;
    char *slash = strrchr(resolved, '/');
    if (!slash)
        return -1;
    *slash = '\0'; /* the adapter the device sits on */
    slash = strrchr(resolved, '/');
    snprintf(path, sizeof path, "/dev/%s", slash + 1);
    int fd = open(path, O_RDWR | O_CLOEXEC);
    if (fd < 0)
        return -1;
    /* the address belongs to a kernel driver, which does not touch these registers */
    if (xioctl(fd, I2C_SLAVE_FORCE, (void *)(long)address) < 0) {
        close(fd);
        return -1;
    }
    return fd;
}

static int sensor_write(int fd, int reg, int value)
{
    uint8_t b[3] = { (uint8_t)(reg >> 8), (uint8_t)reg, (uint8_t)value };
    return write(fd, b, 3) == 3 ? 0 : -1;
}

static int pmic_write(int fd, int reg, int value)
{
    uint8_t b[2] = { (uint8_t)reg, (uint8_t)value };
    return write(fd, b, 2) == 2 ? 0 : -1;
}

static int pmic_open(void)
{
    int fd = i2c_open(PMIC_I2C, PMIC_ADDR);
    uint8_t reg = 0xff, id = 0;
    if (fd >= 0 && (write(fd, &reg, 1) != 1 || read(fd, &id, 1) != 1 || id != PMIC_REVID)) {
        close(fd);
        return -1;
    }
    return fd;
}

static void led_off(void)
{
    int fd = pmic_open();
    if (fd < 0)
        return;
    pmic_write(fd, 0x36, 0); /* WLEDCTL */
    pmic_write(fd, 0x35, 0); /* WLEDC2 */
    pmic_write(fd, 0x2f, 0); /* WLEDMAXF */
    close(fd);
}

/* 0 when written; the kernel refuses (EBUSY) if the front camera's driver has taken the LED's sysfs away */
static int privacy_led(int on)
{
    static int warned;
    int fd = open(PRIVACY_LED, O_WRONLY | O_CLOEXEC);
    int ok = fd >= 0 && write(fd, on ? "1" : "0", 1) == 1;
    if (!ok && !warned) {
        warned = 1;
        sys_say("cannot switch the white camera light");
    }
    if (fd >= 0)
        close(fd);
    return ok ? 0 : -1;
}

static int led_on(void)
{
    int pmic = pmic_open(), sensor = i2c_open(SENSOR_I2C, SENSOR_ADDR);
    int failed = pmic < 0 || sensor < 0;
    if (!failed) {
        failed |= pmic_write(pmic, 0x2f, LED_CURRENT);
        failed |= pmic_write(pmic, 0x35, LED_CURRENT);
        failed |= pmic_write(pmic, 0x36, 0x0c); /* flash mode, level trigger, enabled, channel 1 off */
        failed |= sensor_write(sensor, 0x3b8e, PULSE_LINES >> 8);
        failed |= sensor_write(sensor, 0x3b8f, PULSE_LINES & 0xff);
        failed |= sensor_write(sensor, 0x3b81, 0xff); /* strobe at every frame */
        failed |= sensor_write(sensor, 0x3005, 0x08); /* strobe pin driven */
    }
    if (failed) /* the camera still works in a lit room */
        say("the infrared LED could not be programmed");
    if (pmic >= 0)
        close(pmic);
    if (sensor >= 0)
        close(sensor);
    return failed ? -1 : 0;
}

/* ---- the media graph: ov7251 -> ipu3-csi2 N -> ipu3-cio2 N ---- */

struct graph {
    int media;
    struct media_entity_desc sensor, csi, video;
    char sensor_node[64], csi_node[64], video_node[64];
};

static int node_of(const struct media_entity_desc *e, char *out, size_t size)
{
    char path[64], line[128];
    snprintf(path, sizeof path, "/sys/dev/char/%u:%u/uevent", e->dev.major, e->dev.minor);
    FILE *f = fopen(path, "re");
    if (!f)
        return -1;
    int found = -1;
    while (fgets(line, sizeof line, f)) {
        if (!strncmp(line, "DEVNAME=", 8)) {
            line[strcspn(line, "\n")] = '\0';
            snprintf(out, size, "/dev/%.48s", line + 8);
            found = 0;
        }
    }
    fclose(f);
    return found;
}

static int entity(int media, unsigned id, struct media_entity_desc *e)
{
    memset(e, 0, sizeof *e);
    e->id = id;
    return xioctl(media, MEDIA_IOC_ENUM_ENTITIES, e);
}

/* the link leaving pad `pad` of `from`; with `sink` filled in */
static int outgoing(int media, const struct media_entity_desc *from, int pad, struct media_link_desc *link)
{
    struct media_pad_desc pads[16];
    struct media_link_desc links[32];
    struct media_links_enum le = { .entity = from->id, .pads = pads, .links = links };
    if (from->pads > 16 || from->links > 32 || xioctl(media, MEDIA_IOC_ENUM_LINKS, &le) < 0)
        return -1;
    for (int i = 0; i < from->links; i++) {
        if (links[i].source.entity == from->id && links[i].source.index == pad) {
            *link = links[i];
            return 0;
        }
    }
    return -1;
}

static int graph_open(struct graph *g)
{
    glob_t found;
    if (glob("/dev/media*", 0, NULL, &found))
        return -1;
    g->media = -1;
    for (size_t i = 0; i < found.gl_pathc && g->media < 0; i++) {
        int fd = open(found.gl_pathv[i], O_RDWR | O_CLOEXEC);
        struct media_device_info info = { 0 };
        if (fd >= 0 && !xioctl(fd, MEDIA_IOC_DEVICE_INFO, &info) && !strcmp(info.driver, "ipu3-cio2"))
            g->media = fd;
        else if (fd >= 0)
            close(fd);
    }
    globfree(&found);
    if (g->media < 0)
        return -1;

    struct media_entity_desc e;
    struct media_link_desc link;
    for (unsigned id = MEDIA_ENT_ID_FLAG_NEXT; !entity(g->media, id, &e); id = e.id | MEDIA_ENT_ID_FLAG_NEXT) {
        if (strncmp(e.name, "ov7251 ", 7))
            continue;
        g->sensor = e;
        if (outgoing(g->media, &g->sensor, 0, &link) || entity(g->media, link.sink.entity, &g->csi)
            || outgoing(g->media, &g->csi, 1, &link) || entity(g->media, link.sink.entity, &g->video))
            break;
        if (node_of(&g->sensor, g->sensor_node, sizeof g->sensor_node)
            || node_of(&g->csi, g->csi_node, sizeof g->csi_node)
            || node_of(&g->video, g->video_node, sizeof g->video_node))
            break;
        return 0;
    }
    close(g->media);
    return -1;
}

static int graph_link(struct graph *g, int enable)
{
    struct media_link_desc link;
    if (outgoing(g->media, &g->sensor, 0, &link))
        return -1;
    link.flags = enable ? MEDIA_LNK_FL_ENABLED : 0;
    return xioctl(g->media, MEDIA_IOC_SETUP_LINK, &link);
}

static int pad_format(const char *node, int pad)
{
    struct v4l2_subdev_format f = { .which = V4L2_SUBDEV_FORMAT_ACTIVE, .pad = (unsigned)pad };
    f.format.width = IR_WIDTH;
    f.format.height = IR_HEIGHT;
    f.format.code = MEDIA_BUS_FMT_Y10_1X10;
    f.format.field = V4L2_FIELD_NONE;
    int fd = open(node, O_RDWR | O_CLOEXEC);
    if (fd < 0)
        return -1;
    int r = xioctl(fd, VIDIOC_SUBDEV_S_FMT, &f);
    close(fd);
    return r;
}

static void set_exposure(int fd, int exposure, int gain)
{
    struct v4l2_control c = { .id = V4L2_CID_EXPOSURE, .value = exposure };
    xioctl(fd, VIDIOC_S_CTRL, &c);
    c.id = V4L2_CID_GAIN;
    c.value = gain;
    xioctl(fd, VIDIOC_S_CTRL, &c);
}

/* ---- capture ---- */

struct camera {
    struct graph graph;
    int video, sensor, exposure, gain, dark, led_failed, privacy;
    double privacy_off_at; /* the white light goes out then, unless the camera started again (0: nothing pending) */
    unsigned frames;
    void *map[BUFFERS];
    size_t length[BUFFERS];
};

static void camera_stop(struct camera *c)
{
    enum v4l2_buf_type type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
    led_off();
    /* only if lit here (after a failed start the front camera may be the one using it); and a little later: face enrollment
     * hands the cameras back and forth at every pose, and the light going off and on each time flickered like a strobe
     * (owner, 2026-12-10). The main loop puts it out after PRIVACY_HOLD_S unless the camera starts again. */
    if (c->privacy)
        c->privacy_off_at = now() + PRIVACY_HOLD_S;
    c->privacy = 0;
    if (c->video >= 0) {
        xioctl(c->video, VIDIOC_STREAMOFF, &type);
        for (int i = 0; i < BUFFERS; i++) {
            if (c->map[i])
                munmap(c->map[i], c->length[i]);
            c->map[i] = NULL;
        }
        close(c->video);
        c->video = -1;
    }
    if (c->sensor >= 0) {
        close(c->sensor);
        c->sensor = -1;
    }
    if (c->frames)
        fprintf(stderr, "irbridge: camera off after %u frames\n", c->frames);
    c->frames = 0;
    if (c->graph.media >= 0) {
        graph_link(&c->graph, 0); /* the graph as the other camera software expects it */
        close(c->graph.media);
        c->graph.media = -1;
    }
}

static int camera_start(struct camera *c)
{
    memset(c, 0, sizeof *c);
    c->video = c->sensor = c->graph.media = -1;
    if (graph_open(&c->graph)) {
        say("the infrared sensor is not in the media graph");
        return -1;
    }
    if (graph_link(&c->graph, 1) || pad_format(c->graph.sensor_node, 0) || pad_format(c->graph.csi_node, 0)
        || pad_format(c->graph.csi_node, 1)) {
        sys_say("cannot set up the media graph");
        goto fail;
    }
    c->sensor = open(c->graph.sensor_node, O_RDWR | O_CLOEXEC);
    c->video = open(c->graph.video_node, O_RDWR | O_CLOEXEC | O_NONBLOCK);
    if (c->sensor < 0 || c->video < 0) {
        sys_say("cannot open the camera");
        goto fail;
    }
    c->exposure = IR_EXPOSURE_MAX;
    c->gain = 128;
    set_exposure(c->sensor, c->exposure, c->gain);

    struct v4l2_format f = { .type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE };
    f.fmt.pix_mp.width = IR_WIDTH;
    f.fmt.pix_mp.height = IR_HEIGHT;
    f.fmt.pix_mp.pixelformat = V4L2_PIX_FMT_IPU3_Y10;
    f.fmt.pix_mp.num_planes = 1;
    struct v4l2_requestbuffers req = { .count = BUFFERS, .type = f.type, .memory = V4L2_MEMORY_MMAP };
    if (xioctl(c->video, VIDIOC_S_FMT, &f) || f.fmt.pix_mp.plane_fmt[0].bytesperline != IR_STRIDE
        || xioctl(c->video, VIDIOC_REQBUFS, &req) || req.count < BUFFERS) {
        sys_say("cannot set the capture format");
        goto fail;
    }
    for (int i = 0; i < BUFFERS; i++) {
        struct v4l2_plane plane = { 0 };
        struct v4l2_buffer b = { .type = f.type, .memory = V4L2_MEMORY_MMAP, .index = (unsigned)i,
                                 .length = 1, .m.planes = &plane };
        if (xioctl(c->video, VIDIOC_QUERYBUF, &b) || plane.length < (size_t)IR_STRIDE * IR_HEIGHT)
            goto fail;
        c->length[i] = plane.length;
        void *m = mmap(NULL, plane.length, PROT_READ, MAP_SHARED, c->video, plane.m.mem_offset);
        if (m == MAP_FAILED)
            goto fail;
        c->map[i] = m;
        if (xioctl(c->video, VIDIOC_QBUF, &b))
            goto fail;
    }
    enum v4l2_buf_type type = f.type;
    if (xioctl(c->video, VIDIOC_STREAMON, &type)) {
        sys_say("cannot start the camera");
        goto fail;
    }
    c->privacy = privacy_led(1) == 0;
    c->privacy_off_at = 0;
    /* the LED comes after a frame without it (camera_frame), and after STREAMON: the sensor driver loads its register
     * table there */
    return 0;
fail:
    camera_stop(c);
    return -1;
}

static void led_report(const struct camera *c, int lit)
{
    const char *led = c->led_failed ? "failed" : lit - c->dark >= LED_MIN_GAIN ? "on" : "dark";
    fprintf(stderr, "irbridge: camera on; frame level %d without the LED, %d with it: LED %s\n", c->dark, lit, led);
    FILE *f = fopen(STATE ".new", "we");
    if (!f)
        return;
    fprintf(f, "{\"led\": \"%s\", \"dark\": %d, \"lit\": %d, \"time\": %ld}\n", led, c->dark, lit, (long)time(NULL));
    if (fchmod(fileno(f), 0644) || fclose(f))
        return;
    rename(STATE ".new", STATE);
}

/* one frame from the camera to the loopback nodes (app < 0: none) */
static int camera_frame(struct camera *c, int sink, int app)
{
    static uint8_t img[IR_WIDTH * IR_HEIGHT];
    struct v4l2_plane plane = { 0 };
    struct v4l2_buffer b = { .type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE, .memory = V4L2_MEMORY_MMAP,
                             .length = 1, .m.planes = &plane };
    if (xioctl(c->video, VIDIOC_DQBUF, &b))
        return errno == EAGAIN ? 0 : -1;
    int usable = !(b.flags & V4L2_BUF_FLAG_ERROR) && b.index < BUFFERS;
    if (usable)
        ir_unpack(c->map[b.index], img);
    if (xioctl(c->video, VIDIOC_QBUF, &b))
        return -1;
    if (!usable || ++c->frames < DARK_FRAME) /* the first frames are not exposed yet */
        return 0;
    if (c->frames == DARK_FRAME) {
        c->dark = ir_meter(img);
        c->led_failed = led_on() != 0;
    } else if (c->frames == LIT_FRAME) {
        led_report(c, ir_meter(img));
    }
    if (write(sink, img, sizeof img) != (ssize_t)sizeof img)
        sys_say("cannot write to the face unlock node");
    if (app >= 0 && write(app, img, sizeof img) != (ssize_t)sizeof img)
        sys_say("cannot write to the apps' node");
    /* the exposure stays as it was until both levels are measured */
    if (c->frames > LIT_FRAME && c->frames % 3 == 0 && ir_auto(ir_meter(img), &c->exposure, &c->gain))
        set_exposure(c->sensor, c->exposure, c->gain);
    return 0;
}

/* ---- the loopback node ---- */

/* Black frames in every buffer: a new reader must never get the last face seen. */
static void sink_blank(int sink)
{
    static const uint8_t black[IR_WIDTH * IR_HEIGHT];
    for (int i = 0; i < SINK_BUFFERS + 1; i++)
        if (write(sink, black, sizeof black) != (ssize_t)sizeof black)
            sys_say("cannot blank the loopback node");
}

/* root:video 0660 and no ACL: udev and logind give the seat user a write ACL on every camera */
static void sink_protect(void)
{
    struct stat st;
    struct group *video = getgrnam("video");
    if (getxattr(SINK_NODE, "system.posix_acl_access", NULL, 0) > 0
        && removexattr(SINK_NODE, "system.posix_acl_access"))
        sys_say("cannot remove the ACL of the loopback node");
    if (video && !stat(SINK_NODE, &st) && ((st.st_mode & 07777) != 0660 || st.st_uid || st.st_gid != video->gr_gid)) {
        if (chown(SINK_NODE, 0, video->gr_gid) || chmod(SINK_NODE, 0660))
            sys_say("cannot restrict the loopback node");
    }
}

static int sink_open(const char *node, const char *name)
{
    int fd = open(node, O_RDWR | O_CLOEXEC);
    if (fd < 0) {
        fprintf(stderr, "irbridge: cannot open %s: %s\n", node, strerror(errno));
        return -1;
    }
    struct v4l2_capability cap = { 0 };
    if (xioctl(fd, VIDIOC_QUERYCAP, &cap) || strcmp((const char *)cap.card, name)) {
        fprintf(stderr, "irbridge: %s is not the node \"%s\" of this service\n", node, name);
        close(fd);
        return -1;
    }
    struct v4l2_format f = { .type = V4L2_BUF_TYPE_VIDEO_OUTPUT };
    f.fmt.pix.width = IR_WIDTH;
    f.fmt.pix.height = IR_HEIGHT;
    f.fmt.pix.pixelformat = V4L2_PIX_FMT_GREY;
    f.fmt.pix.field = V4L2_FIELD_NONE;
    f.fmt.pix.bytesperline = IR_WIDTH;
    f.fmt.pix.sizeimage = IR_WIDTH * IR_HEIGHT;
    f.fmt.pix.colorspace = V4L2_COLORSPACE_SRGB;
    if (xioctl(fd, VIDIOC_S_FMT, &f)) {
        sys_say("cannot set the format of the loopback node");
        close(fd);
        return -1;
    }
    struct v4l2_event_subscription sub = { .type = EVENT_CLIENT_USAGE, .flags = V4L2_EVENT_SUB_FL_SEND_INITIAL };
    if (xioctl(fd, VIDIOC_SUBSCRIBE_EVENT, &sub)) {
        sys_say("this v4l2loopback does not report readers");
        close(fd);
        return -1;
    }
    sink_blank(fd);
    return fd;
}

static int write_marker(void)
{
    struct graph g;
    if (graph_open(&g))
        return -1;
    close(g.media);
    FILE *f = fopen(MARKER ".new", "we");
    if (!f)
        return -1;
    fprintf(f, "%s\n%s\n", g.video_node, SINK_NODE);
    if (fchmod(fileno(f), 0644) || fclose(f))
        return -1;
    return rename(MARKER ".new", MARKER);
}

int main(void)
{
    struct sigaction sa = { .sa_handler = on_signal };
    sigaction(SIGTERM, &sa, NULL);
    sigaction(SIGINT, &sa, NULL);
    umask(022);

    led_off();
    int sink = sink_open(SINK_NODE, SINK_NAME);
    if (sink < 0)
        return 1;
    int app = sink_open(APP_NODE, APP_NAME); /* without it face unlock still works */
    int watch = inotify_init1(IN_CLOEXEC | IN_NONBLOCK);
    if (watch < 0 || inotify_add_watch(watch, SINK_NODE, IN_ATTRIB) < 0) {
        sys_say("cannot watch the loopback node");
        return 1;
    }
    sink_protect();
    if (write_marker()) {
        say("cannot write " MARKER " (is the infrared sensor there?)");
        return 1;
    }

    struct camera cam = { .video = -1, .sensor = -1, .graph = { .media = -1 } };
    int readers[2] = { 0, 0 }, wanted = 0, gave_up = 0, status = 0; /* readers of Gaze's node and of the apps' */
    double started = 0, last_frame = 0;
    while (!quit) {
        struct pollfd fds[4] = { { .fd = sink, .events = POLLPRI }, { .fd = watch, .events = POLLIN },
                                 { .fd = cam.video, .events = POLLIN }, { .fd = app, .events = POLLPRI } };
        int timeout = cam.video >= 0 ? 500 : cam.privacy_off_at > 0 ? 250 : -1;
        if (poll(fds, 4, timeout) < 0) {
            if (errno == EINTR)
                continue;
            sys_say("poll");
            status = 1;
            break;
        }
        if (cam.privacy_off_at > 0 && cam.video < 0 && now() >= cam.privacy_off_at) {
            privacy_led(0);
            cam.privacy_off_at = 0;
        }
        if (fds[1].revents) {
            char events[1024];
            while (read(watch, events, sizeof events) > 0) {
            }
            sink_protect();
        }
        for (int n = 0; n < 2; n++) {
            int fd = n ? app : sink;
            if (fd < 0 || !(fds[n ? 3 : 0].revents & POLLPRI))
                continue;
            struct v4l2_event ev = { 0 };
            while (!xioctl(fd, VIDIOC_DQEVENT, &ev)) {
                if (ev.type == EVENT_CLIENT_USAGE) {
                    __u32 count;
                    memcpy(&count, ev.u.data, sizeof count);
                    readers[n] = count > 0;
                }
                if (!ev.pending)
                    break;
            }
        }
        if (wanted != (readers[0] || readers[1])) {
            wanted = readers[0] || readers[1];
            gave_up = 0; /* a new reader, or none: try again next time */
        }
        if (cam.video >= 0 && (fds[2].revents & POLLIN)) {
            unsigned before = cam.frames;
            if (camera_frame(&cam, sink, readers[1] ? app : -1)) {
                sys_say("capture failed");
                camera_stop(&cam);
                sink_blank(sink);
                if (app >= 0)
                    sink_blank(app);
                gave_up = 1;
            } else if (cam.frames != before) {
                last_frame = now();
            }
        }
        if (cam.video >= 0 && (now() - last_frame > STALL_MS / 1000.0
                               || (!readers[1] && now() - started > MAX_STREAM_SECONDS))) {
            say("no frames, or a reader that never stops: camera and LED off");
            camera_stop(&cam);
            sink_blank(sink);
            if (app >= 0)
                sink_blank(app);
            gave_up = 1;
        }
        if (wanted && !gave_up && cam.video < 0) {
            if (camera_start(&cam))
                gave_up = 1;
            else
                started = last_frame = now();
        } else if (!wanted && cam.video >= 0) {
            camera_stop(&cam);
            sink_blank(sink);
            if (app >= 0)
                sink_blank(app);
        }
    }
    camera_stop(&cam);
    if (cam.privacy_off_at > 0)
        privacy_led(0);
    sink_blank(sink);
    if (app >= 0)
        sink_blank(app);
    unlink(MARKER);
    return status;
}
