#include "lur_http.h"

#include <ctype.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

typedef struct LurHttpResp {
  int32_t status;
  char *body;
  char *error;
} LurHttpResp;

static char *lur_strdup(const char *s) {
  if (s == NULL) {
    s = "";
  }
  size_t n = strlen(s);
  char *copy = (char *)malloc(n + 1);
  if (copy == NULL) {
    return NULL;
  }
  memcpy(copy, s, n + 1);
  return copy;
}

static int lur_http_url_valid(const char *url) {
  if (url == NULL) {
    return 0;
  }
  return strncmp(url, "http://", 7) == 0 || strncmp(url, "https://", 8) == 0;
}

static int lur_is_dir(const char *path) {
  struct stat st;
  if (path == NULL || stat(path, &st) != 0) {
    return 0;
  }
  return S_ISDIR(st.st_mode);
}

static int lur_is_regular_file(const char *path) {
  struct stat st;
  if (path == NULL || stat(path, &st) != 0) {
    return 0;
  }
  return S_ISREG(st.st_mode);
}

// Mirrors NativeUiHeadlessCanvas.cpp `status:N` script directive (default 404).
static int32_t lur_missing_status(void) {
  const char *script = getenv("PS_UI_CANVAS_SCRIPT");
  int32_t status = 404;
  if (script == NULL || *script == '\0') {
    return status;
  }
  const char *p = script;
  while (*p != '\0') {
    const char *semi = strchr(p, ';');
    size_t len = semi != NULL ? (size_t)(semi - p) : strlen(p);
    if (len > 7 && strncmp(p, "status:", 7) == 0) {
      char *end = NULL;
      long val = strtol(p + 7, &end, 10);
      if (end != p + 7) {
        status = (int32_t)val;
      }
    }
    if (semi == NULL) {
      break;
    }
    p = semi + 1;
  }
  return status;
}

// Exact match of NativeUiHeadlessHttp.cpp fixtureFor(url).
static char *lur_fixture_for(const char *url) {
  const char *folder = getenv("PS_UI_HTTP_FIXTURES");
  if (folder == NULL || *folder == '\0' || url == NULL) {
    return NULL;
  }
  const char *scheme = strstr(url, "://");
  if (scheme == NULL) {
    return NULL;
  }
  const char *path_start = strchr(scheme + 3, '/');
  const char *path_raw = path_start != NULL ? path_start + 1 : "";
  const char *question = strchr(path_raw, '?');
  size_t path_len = question != NULL ? (size_t)(question - path_raw) : strlen(path_raw);
  const char *query = question != NULL ? question + 1 : "";

  size_t folder_len = strlen(folder);
  int need_slash = (folder_len > 0 && folder[folder_len - 1] != '/') ? 1 : 0;
  size_t base_cap = folder_len + need_slash + path_len + 8; // room for "/index\0"
  char *file = (char *)malloc(base_cap);
  if (file == NULL) {
    return NULL;
  }
  memcpy(file, folder, folder_len);
  size_t pos = folder_len;
  if (need_slash && path_len > 0) {
    file[pos++] = '/';
  }
  memcpy(file + pos, path_raw, path_len);
  pos += path_len;
  file[pos] = '\0';

  if (lur_is_dir(file)) {
    if (pos > 0 && file[pos - 1] != '/') {
      file[pos++] = '/';
    }
    memcpy(file + pos, "index", 6);
    pos += 5;
  }

  // A file for one query wins over the file of the path:
  // `items__IncludeItemTypes_Audio` (every byte that is not alnum becomes '_',
  // leaving out `api_key=` and `X-Plex-Token=`).
  size_t query_len = strlen(query);
  if (query_len > 0) {
    char *keyed = (char *)malloc(query_len + 2);
    if (keyed != NULL) {
      size_t klen = 0;
      const char *p = query;
      while (*p != '\0') {
        const char *amp = strchr(p, '&');
        size_t plen = amp != NULL ? (size_t)(amp - p) : strlen(p);
        int skip = (plen == 0) ||
                   (plen >= 8 && strncmp(p, "api_key=", 8) == 0) ||
                   (plen >= 13 && strncmp(p, "X-Plex-Token=", 13) == 0);
        if (!skip) {
          keyed[klen++] = '_';
          for (size_t i = 0; i < plen; i++) {
            unsigned char ch = (unsigned char)p[i];
            keyed[klen++] = isalnum(ch) ? (char)ch : '_';
          }
        }
        if (amp == NULL) {
          break;
        }
        p = amp + 1;
      }
      keyed[klen] = '\0';

      if (klen > 0) {
        size_t wq_len = pos + 1 + klen;
        char *with_query = (char *)malloc(wq_len + 1);
        if (with_query != NULL) {
          memcpy(with_query, file, pos);
          with_query[pos] = '_';
          memcpy(with_query + pos + 1, keyed, klen + 1);
          if (lur_is_regular_file(with_query)) {
            free(keyed);
            free(file);
            return with_query;
          }
          free(with_query);
        }
      }
      free(keyed);
    }
  }

  if (lur_is_regular_file(file)) {
    return file;
  }
  free(file);
  return NULL;
}

static char *lur_read_file(const char *path) {
  FILE *fp = fopen(path, "rb");
  if (fp == NULL) {
    return lur_strdup("");
  }
  if (fseek(fp, 0, SEEK_END) != 0) {
    fclose(fp);
    return lur_strdup("");
  }
  long sz = ftell(fp);
  if (sz < 0) {
    fclose(fp);
    return lur_strdup("");
  }
  rewind(fp);
  char *buf = (char *)malloc((size_t)sz + 1);
  if (buf == NULL) {
    fclose(fp);
    return NULL;
  }
  size_t got = sz > 0 ? fread(buf, 1, (size_t)sz, fp) : 0;
  fclose(fp);
  buf[got] = '\0';
  return buf;
}

static int lur_mkdirs_for_file(const char *path) {
  if (path == NULL || *path == '\0') {
    return -1;
  }
  char *dup = lur_strdup(path);
  if (dup == NULL) {
    return -1;
  }
  char *slash = strrchr(dup, '/');
  if (slash == NULL) {
    free(dup);
    return 0;
  }
  *slash = '\0';
  if (dup[0] == '\0') {
    free(dup);
    return 0;
  }
  for (char *p = dup + 1; *p != '\0'; p++) {
    if (*p == '/') {
      *p = '\0';
      if (mkdir(dup, 0755) != 0 && errno != EEXIST) {
        free(dup);
        return -1;
      }
      *p = '/';
    }
  }
  if (mkdir(dup, 0755) != 0 && errno != EEXIST) {
    free(dup);
    return -1;
  }
  free(dup);
  return 0;
}

static int lur_copy_file(const char *src_path, const char *dst_path) {
  if (lur_mkdirs_for_file(dst_path) != 0) {
    return -1;
  }
  FILE *in = fopen(src_path, "rb");
  if (in == NULL) {
    return -1;
  }
  FILE *out = fopen(dst_path, "wb");
  if (out == NULL) {
    fclose(in);
    return -1;
  }
  char buf[8192];
  size_t n;
  int failed = 0;
  while ((n = fread(buf, 1, sizeof(buf), in)) > 0) {
    if (fwrite(buf, 1, n, out) != n) {
      failed = 1;
      break;
    }
  }
  if (ferror(in)) {
    failed = 1;
  }
  fclose(in);
  if (fclose(out) != 0) {
    failed = 1;
  }
  return failed ? -1 : 0;
}

uint64_t lur_http_request(const char *method,
                          const char *url,
                          const char *headers,
                          const char *body,
                          int32_t timeout_ms) {
  (void)method;
  (void)headers;
  (void)body;
  (void)timeout_ms;

  LurHttpResp *resp = (LurHttpResp *)calloc(1, sizeof(LurHttpResp));
  if (resp == NULL) {
    return 0;
  }
  if (!lur_http_url_valid(url)) {
    resp->status = 0;
    resp->error = lur_strdup("invalid url");
    return (uint64_t)(uintptr_t)resp;
  }

  char *file = lur_fixture_for(url);
  if (file == NULL) {
    resp->status = lur_missing_status();
    resp->body = lur_strdup("");
  } else {
    resp->status = 200;
    resp->body = lur_read_file(file);
    free(file);
  }
  return (uint64_t)(uintptr_t)resp;
}

int32_t lur_http_resp_status(uint64_t handle) {
  if (handle == 0) {
    return 0;
  }
  const LurHttpResp *resp = (const LurHttpResp *)(uintptr_t)handle;
  return resp->status;
}

const char *lur_http_resp_body(uint64_t handle) {
  if (handle == 0) {
    return "";
  }
  const LurHttpResp *resp = (const LurHttpResp *)(uintptr_t)handle;
  return resp->body != NULL ? resp->body : "";
}

const char *lur_http_resp_error(uint64_t handle) {
  if (handle == 0) {
    return "";
  }
  const LurHttpResp *resp = (const LurHttpResp *)(uintptr_t)handle;
  return resp->error != NULL ? resp->error : "";
}

void lur_http_resp_free(uint64_t handle) {
  if (handle == 0) {
    return;
  }
  LurHttpResp *resp = (LurHttpResp *)(uintptr_t)handle;
  free(resp->body);
  free(resp->error);
  free(resp);
}

int32_t lur_http_download(const char *url,
                          const char *headers,
                          const char *dest_path,
                          int32_t timeout_ms) {
  (void)headers;
  (void)timeout_ms;

  if (!lur_http_url_valid(url) || dest_path == NULL || *dest_path == '\0') {
    return 0;
  }
  char *file = lur_fixture_for(url);
  if (file == NULL) {
    return lur_missing_status();
  }

  int32_t status = lur_copy_file(file, dest_path) == 0 ? 200 : 0;

  // The accent sidecar of an image travels with it.
  size_t flen = strlen(file);
  char *accent_src = (char *)malloc(flen + 8);
  if (accent_src != NULL) {
    memcpy(accent_src, file, flen);
    memcpy(accent_src + flen, ".accent", 8);
    if (lur_is_regular_file(accent_src)) {
      size_t dlen = strlen(dest_path);
      char *accent_dst = (char *)malloc(dlen + 8);
      if (accent_dst != NULL) {
        memcpy(accent_dst, dest_path, dlen);
        memcpy(accent_dst + dlen, ".accent", 8);
        lur_copy_file(accent_src, accent_dst);
        free(accent_dst);
      }
    }
    free(accent_src);
  }

  free(file);
  return status;
}
