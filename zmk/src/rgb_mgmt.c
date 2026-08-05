/*
 * Custom mcumgr group for host-controlled per-key RGB.
 *
 * Lets a host script drive the rainy_rgb engine's direct-pixel mode over the
 * same SMP transport as firmware updates (USB CDC-ACM serial; BLE transport
 * works too if enabled).
 *
 * Group ID 65 (MGMT_GROUP_ID_PERUSER + 1), 6 commands:
 *   0: set    {"px": bstr}                 -> {"rc": int}
 *             px = N quads of [keymap_position, r, g, b]. First set after
 *             normal mode starts from an all-black frame.
 *   1: fill   {"r": uint, "g": uint, "b": uint} -> {"rc": int}
 *   2: clear  {}                            -> {"rc": int}  (back to effects)
 *   3: info   (read)                        -> {"rc": 0, "n": 83, "host": bool}
 *   4: frame  {"rgb": bstr}                 -> {"rc": int}
 *             rgb = 83 position-ordered [r, g, b] triplets.
 *   5: os     read -> {"rc": 0, "win": bool}; write {"win": bool}.
 *             Layer 2 is the Windows modifier overlay; the choice persists.
 *
 * Positions are keymap positions (0..82, ISO row-major) — the engine's
 * led_map translates to physical LED indices, so the same host code works
 * on ISO and ANSI boards. Host mode is not persisted; any physical Fn+RGB
 * control exits it (escape hatch in engine.c).
 *
 * SPDX-License-Identifier: MIT
 */

#include <zephyr/kernel.h>
#include <zephyr/mgmt/mcumgr/mgmt/mgmt.h>
#include <zephyr/mgmt/mcumgr/mgmt/handlers.h>
#include <zephyr/mgmt/mcumgr/smp/smp.h>
#include <zcbor_common.h>
#include <zcbor_decode.h>
#include <zcbor_encode.h>
#include <mgmt/mcumgr/util/zcbor_bulk.h>
#include <zephyr/logging/log.h>
#include <zephyr/settings/settings.h>
#include <zmk/keymap.h>

#include "rainy_rgb/engine.h"

LOG_MODULE_REGISTER(rgb_mgmt, LOG_LEVEL_INF);

#define RGB_MGMT_GROUP_ID   (MGMT_GROUP_ID_PERUSER + 1)

#define RGB_MGMT_ID_SET     0
#define RGB_MGMT_ID_FILL    1
#define RGB_MGMT_ID_CLEAR   2
#define RGB_MGMT_ID_INFO    3
#define RGB_MGMT_ID_FRAME   4
#define RGB_MGMT_ID_OS      5

#define RGB_MGMT_WINDOWS_LAYER 2
#define RGB_MGMT_OS_KEY "rainy75/os_mode"

#define RGB_MGMT_POSITIONS  83
/* 4 bytes per pixel quad; full board in one request still fits the SMP
 * netbuf, but cap defensively. */
#define RGB_MGMT_MAX_QUADS  RGB_MGMT_POSITIONS

static bool rgb_mgmt_saved_windows;

static int rgb_mgmt_apply_os(bool windows)
{
	int rc = windows
		? zmk_keymap_layer_activate(RGB_MGMT_WINDOWS_LAYER, false)
		: zmk_keymap_layer_deactivate(RGB_MGMT_WINDOWS_LAYER, false);
	if (rc < 0) {
		LOG_ERR("os mode: layer update failed: %d", rc);
		return rc;
	}
	rgb_mgmt_saved_windows = windows;
	return 0;
}

static int rgb_mgmt_settings_set(const char *name, size_t len,
				 settings_read_cb read_cb, void *cb_arg)
{
	const char *next;
	if (!settings_name_steq(name, "os_mode", &next) || next) {
		return -ENOENT;
	}
	if (len != sizeof(rgb_mgmt_saved_windows)) {
		return -EINVAL;
	}
	int rc = read_cb(cb_arg, &rgb_mgmt_saved_windows,
			 sizeof(rgb_mgmt_saved_windows));
	return rc < 0 ? rc : 0;
}

static int rgb_mgmt_settings_commit(void)
{
	return rgb_mgmt_apply_os(rgb_mgmt_saved_windows);
}

SETTINGS_STATIC_HANDLER_DEFINE(rainy75_os, "rainy75", NULL,
			       rgb_mgmt_settings_set,
			       rgb_mgmt_settings_commit, NULL);

static int rgb_mgmt_set(struct smp_streamer *ctxt)
{
	zcbor_state_t *zse = ctxt->writer->zs;
	zcbor_state_t *zsd = ctxt->reader->zs;
	struct zcbor_string px = {0};
	size_t decoded;

	struct zcbor_map_decode_key_val decode_map[] = {
		ZCBOR_MAP_DECODE_KEY_DECODER("px", zcbor_bstr_decode, &px),
	};

	if (zcbor_map_decode_bulk(zsd, decode_map, ARRAY_SIZE(decode_map),
				  &decoded) != 0) {
		return MGMT_ERR_EINVAL;
	}

	if (px.len == 0 || (px.len % 4) != 0 ||
	    (px.len / 4) > RGB_MGMT_MAX_QUADS) {
		LOG_ERR("set: bad px len %zu", px.len);
		return MGMT_ERR_EINVAL;
	}

	rrgb_host_set_pixels(px.value, px.len / 4);

	bool ok = zcbor_tstr_put_lit(zse, "rc") && zcbor_int32_put(zse, 0);
	return ok ? MGMT_ERR_EOK : MGMT_ERR_EMSGSIZE;
}

static int rgb_mgmt_fill(struct smp_streamer *ctxt)
{
	zcbor_state_t *zse = ctxt->writer->zs;
	zcbor_state_t *zsd = ctxt->reader->zs;
	uint32_t r = 0, g = 0, b = 0;
	size_t decoded;

	struct zcbor_map_decode_key_val decode_map[] = {
		ZCBOR_MAP_DECODE_KEY_DECODER("r", zcbor_uint32_decode, &r),
		ZCBOR_MAP_DECODE_KEY_DECODER("g", zcbor_uint32_decode, &g),
		ZCBOR_MAP_DECODE_KEY_DECODER("b", zcbor_uint32_decode, &b),
	};

	if (zcbor_map_decode_bulk(zsd, decode_map, ARRAY_SIZE(decode_map),
				  &decoded) != 0) {
		return MGMT_ERR_EINVAL;
	}

	if (r > 255 || g > 255 || b > 255) {
		return MGMT_ERR_EINVAL;
	}

	rrgb_host_fill(r, g, b);

	bool ok = zcbor_tstr_put_lit(zse, "rc") && zcbor_int32_put(zse, 0);
	return ok ? MGMT_ERR_EOK : MGMT_ERR_EMSGSIZE;
}

static int rgb_mgmt_clear(struct smp_streamer *ctxt)
{
	zcbor_state_t *zse = ctxt->writer->zs;

	rrgb_host_clear();

	bool ok = zcbor_tstr_put_lit(zse, "rc") && zcbor_int32_put(zse, 0);
	return ok ? MGMT_ERR_EOK : MGMT_ERR_EMSGSIZE;
}

static int rgb_mgmt_frame(struct smp_streamer *ctxt)
{
	zcbor_state_t *zse = ctxt->writer->zs;
	zcbor_state_t *zsd = ctxt->reader->zs;
	struct zcbor_string rgb = {0};
	size_t decoded;

	struct zcbor_map_decode_key_val decode_map[] = {
		ZCBOR_MAP_DECODE_KEY_DECODER("rgb", zcbor_bstr_decode, &rgb),
	};

	if (zcbor_map_decode_bulk(zsd, decode_map, ARRAY_SIZE(decode_map),
				  &decoded) != 0) {
		return MGMT_ERR_EINVAL;
	}
	if (rgb.len != RGB_MGMT_POSITIONS * 3) {
		LOG_ERR("frame: bad rgb len %zu", rgb.len);
		return MGMT_ERR_EINVAL;
	}

	rrgb_host_set_frame(rgb.value, RGB_MGMT_POSITIONS);
	bool ok = zcbor_tstr_put_lit(zse, "rc") && zcbor_int32_put(zse, 0);
	return ok ? MGMT_ERR_EOK : MGMT_ERR_EMSGSIZE;
}


static int rgb_mgmt_os_read(struct smp_streamer *ctxt)
{
	zcbor_state_t *zse = ctxt->writer->zs;
	bool windows = zmk_keymap_layer_active(RGB_MGMT_WINDOWS_LAYER);
	bool ok = zcbor_tstr_put_lit(zse, "rc") && zcbor_int32_put(zse, 0) &&
		  zcbor_tstr_put_lit(zse, "win") && zcbor_bool_put(zse, windows);
	return ok ? MGMT_ERR_EOK : MGMT_ERR_EMSGSIZE;
}

static int rgb_mgmt_os_write(struct smp_streamer *ctxt)
{
	zcbor_state_t *zse = ctxt->writer->zs;
	zcbor_state_t *zsd = ctxt->reader->zs;
	bool windows = false;
	size_t decoded;
	struct zcbor_map_decode_key_val decode_map[] = {
		ZCBOR_MAP_DECODE_KEY_DECODER("win", zcbor_bool_decode, &windows),
	};

	if (zcbor_map_decode_bulk(zsd, decode_map, ARRAY_SIZE(decode_map),
				  &decoded) != 0 || decoded != 1) {
		return MGMT_ERR_EINVAL;
	}
	int rc = rgb_mgmt_apply_os(windows);
	if (rc < 0) {
		return MGMT_ERR_EUNKNOWN;
	}
	rc = settings_save_one(RGB_MGMT_OS_KEY, &windows, sizeof(windows));
	if (rc < 0) {
		LOG_ERR("os mode: settings save failed: %d", rc);
		return MGMT_ERR_EUNKNOWN;
	}
	bool ok = zcbor_tstr_put_lit(zse, "rc") && zcbor_int32_put(zse, 0) &&
		  zcbor_tstr_put_lit(zse, "win") && zcbor_bool_put(zse, windows);
	return ok ? MGMT_ERR_EOK : MGMT_ERR_EMSGSIZE;
}

static int rgb_mgmt_info(struct smp_streamer *ctxt)
{
	zcbor_state_t *zse = ctxt->writer->zs;

	bool ok = zcbor_tstr_put_lit(zse, "rc") && zcbor_int32_put(zse, 0) &&
		  zcbor_tstr_put_lit(zse, "n") &&
		  zcbor_uint32_put(zse, RGB_MGMT_POSITIONS) &&
		  zcbor_tstr_put_lit(zse, "host") &&
		  zcbor_bool_put(zse, rrgb_host_active()) &&
		  zcbor_tstr_put_lit(zse, "win") &&
		  zcbor_bool_put(zse, zmk_keymap_layer_active(RGB_MGMT_WINDOWS_LAYER));
	return ok ? MGMT_ERR_EOK : MGMT_ERR_EMSGSIZE;
}

static const struct mgmt_handler rgb_mgmt_handlers[] = {
	[RGB_MGMT_ID_SET]   = { .mh_read = NULL, .mh_write = rgb_mgmt_set },
	[RGB_MGMT_ID_FILL]  = { .mh_read = NULL, .mh_write = rgb_mgmt_fill },
	[RGB_MGMT_ID_CLEAR] = { .mh_read = NULL, .mh_write = rgb_mgmt_clear },
	[RGB_MGMT_ID_INFO]  = { .mh_read = rgb_mgmt_info, .mh_write = NULL },
	[RGB_MGMT_ID_FRAME] = { .mh_read = NULL, .mh_write = rgb_mgmt_frame },
	[RGB_MGMT_ID_OS]    = { .mh_read = rgb_mgmt_os_read, .mh_write = rgb_mgmt_os_write },
};

static struct mgmt_group rgb_mgmt_group = {
	.mg_handlers = rgb_mgmt_handlers,
	.mg_handlers_count = ARRAY_SIZE(rgb_mgmt_handlers),
	.mg_group_id = RGB_MGMT_GROUP_ID,
};

static void rgb_mgmt_register(void)
{
	mgmt_register_group(&rgb_mgmt_group);
	LOG_INF("rgb_mgmt registered (group %d)", RGB_MGMT_GROUP_ID);
}

MCUMGR_HANDLER_DEFINE(rgb_mgmt, rgb_mgmt_register);
