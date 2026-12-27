/*
 * ios_fps.m -- optional live FPS counter over the game (NFSU2_FPS_OVERLAY=1).
 *
 * Samples the renderer's presented-frame counter twice a second on the UIKit
 * main thread. It is a non-interactive label at the bottom centre, above the
 * SDL/Metal view, so it works with or without the touch controls and never
 * intercepts touches. The renderer's frames come from nv2a_vk/nv2a_metal via
 * xbox_apple_present_note_frame().
 */
#import <UIKit/UIKit.h>
#include <SDL.h>
#include <SDL_syswm.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "apple_present.h"

@interface NFSFpsView : UIView
- (void)setFramesPerSecond:(double)fps;
@end

@implementation NFSFpsView {
    UILabel *_label;
}

- (instancetype)initWithFrame:(CGRect)frame
{
    self = [super initWithFrame:frame];
    if (!self)
        return nil;
    self.backgroundColor = UIColor.clearColor;
    self.userInteractionEnabled = NO;
    self.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;

    _label = [[UILabel alloc] initWithFrame:CGRectZero];
    _label.text = @"-- FPS";
    _label.font = [UIFont monospacedDigitSystemFontOfSize:14 weight:UIFontWeightSemibold];
    _label.textColor = UIColor.whiteColor;
    _label.backgroundColor = [UIColor colorWithWhite:0 alpha:.55];
    _label.textAlignment = NSTextAlignmentCenter;
    _label.layer.cornerRadius = 6;
    _label.layer.masksToBounds = YES;
    _label.userInteractionEnabled = NO;
    _label.accessibilityLabel = @"Frames per second";
    [self addSubview:_label];
    return self;
}

- (void)setFramesPerSecond:(double)fps
{
    _label.text = [NSString stringWithFormat:@"%.0f FPS", fps];
    [self setNeedsLayout];
}

- (void)safeAreaInsetsDidChange
{
    [super safeAreaInsetsDidChange];
    [self setNeedsLayout];
}

- (void)layoutSubviews
{
    [super layoutSubviews];
    UIEdgeInsets in = self.safeAreaInsets;
    [_label sizeToFit];
    CGSize text = _label.bounds.size;
    CGFloat w = text.width + 16;
    CGFloat h = text.height + 6;
    CGFloat x = round((self.bounds.size.width - w) / 2);
    CGFloat y = self.bounds.size.height - MAX(in.bottom, 10) - h - 6;
    _label.frame = CGRectMake(x, y, w, h);
}
@end

static NFSFpsView *s_view;
static double s_last_time;
static uint64_t s_last_frames;

static double fps_now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

/* Called once SDL's Metal view exists, on the UIKit main thread. */
void ios_fps_attach(SDL_Window *window)
{
    const char *e = getenv("NFSU2_FPS_OVERLAY");
    SDL_SysWMinfo info;
    UIView *root;

    if (!(e && strcmp(e, "1") == 0))
        return;
    SDL_VERSION(&info.version);
    if (!window || !SDL_GetWindowWMInfo(window, &info) || info.subsystem != SDL_SYSWM_UIKIT)
        return;
    root = info.info.uikit.window.rootViewController.view;
    if (!root)
        return;
    if (!s_view) {
        s_view = [[NFSFpsView alloc] initWithFrame:root.bounds];
        [root addSubview:s_view];
        fprintf(stderr, "[ios] FPS overlay on\n");
    }
    [root bringSubviewToFront:s_view];
    s_last_time = 0;
    s_last_frames = 0;
}

/* Called from the main event loop; cheap when the overlay is off. */
void ios_fps_update(void)
{
    double now, dt, fps;
    uint64_t frames;

    if (!s_view)
        return;
    now = fps_now();
    frames = xbox_apple_presented_frame_count();
    if (s_last_time == 0) {
        s_last_time = now;
        s_last_frames = frames;
        return;
    }
    dt = now - s_last_time;
    if (dt < 0.5)
        return;
    fps = (double)(frames - s_last_frames) / dt;
    s_last_time = now;
    s_last_frames = frames;
    [s_view setFramesPerSecond:fps];
}
