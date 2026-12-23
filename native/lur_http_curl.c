#include "lur_http.h"

#include <curl/curl.h>
#include <errno.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

typedef struct LurHttpResp {
  int32_t status;
  char *body;
  size_t body_len;
  size_t body_cap;
  char *error;
} LurHttpResp;

static pthread_once_t g_curl_init_once = PTHREAD_ONCE_INIT;

static void lur_curl_global_init(void) {
  curl_global_init(CURL_GLOBAL_DEFAULT);
}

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

static size_t lur_write_mem_cb(void *ptr, size_t size, size_t nmemb, void *userdata) {
  if (size != 0 && nmemb > SIZE_MAX / size) {
    return 0;
  }
  size_t total = size * nmemb;
  LurHttpResp *resp = (LurHttpResp *)userdata;
  if (total == 0) {
    return 0;
  }
  if (resp->body_len + total + 1 > resp->body_cap) {
    size_t new_cap = resp->body_cap == 0 ? 4096 : resp->body_cap;
    while (new_cap < resp->body_len + total + 1) {
      if (new_cap > SIZE_MAX / 2) {
        return 0;
      }
      new_cap *= 2;
    }
    char *grown = (char *)realloc(resp->body, new_cap);
    if (grown == NULL) {
      return 0;
    }
    resp->body = grown;
    resp->body_cap = new_cap;
  }
  memcpy(resp->body + resp->body_len, ptr, total);
  resp->body_len += total;
  resp->body[resp->body_len] = '\0';
  return total;
}

static size_t lur_write_file_cb(void *ptr, size_t size, size_t nmemb, void *userdata) {
  FILE *fp = (FILE *)userdata;
  return fwrite(ptr, size, nmemb, fp);
}

static struct curl_slist *lur_build_headers(const char *headers) {
  if (headers == NULL || *headers == '\0') {
    return NULL;
  }
  struct curl_slist *list = NULL;
  const char *p = headers;
  while (*p != '\0') {
    const char *nl = strchr(p, '\n');
    size_t len = nl != NULL ? (size_t)(nl - p) : strlen(p);
    while (len > 0 && p[len - 1] == '\r') {
      len--;
    }
    if (len > 0) {
      char *line = (char *)malloc(len + 1);
      if (line != NULL) {
        memcpy(line, p, len);
        line[len] = '\0';
        list = curl_slist_append(list, line);
        free(line);
      }
    }
    if (nl == NULL) {
      break;
    }
    p = nl + 1;
  }
  return list;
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

uint64_t lur_http_request(const char *method,
                          const char *url,
                          const char *headers,
                          const char *body,
                          int32_t timeout_ms) {
  LurHttpResp *resp = (LurHttpResp *)calloc(1, sizeof(LurHttpResp));
  if (resp == NULL) {
    return 0;
  }
  if (!lur_http_url_valid(url)) {
    resp->status = 0;
    resp->error = lur_strdup("invalid url");
    return (uint64_t)(uintptr_t)resp;
  }

  pthread_once(&g_curl_init_once, lur_curl_global_init);

  CURL *curl = curl_easy_init();
  if (curl == NULL) {
    resp->status = 0;
    resp->error = lur_strdup("curl_easy_init failed");
    return (uint64_t)(uintptr_t)resp;
  }

  char errbuf[CURL_ERROR_SIZE];
  errbuf[0] = '\0';

  long effective_timeout = timeout_ms > 0 ? (long)timeout_ms : 30000L;
  long connect_timeout = effective_timeout < 10000L ? effective_timeout : 10000L;

  curl_easy_setopt(curl, CURLOPT_URL, url);
  curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
  curl_easy_setopt(curl, CURLOPT_FOLLOWLOCATION, 1L);
  curl_easy_setopt(curl, CURLOPT_MAXREDIRS, 10L);
  curl_easy_setopt(curl, CURLOPT_TIMEOUT_MS, effective_timeout);
  curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT_MS, connect_timeout);
  curl_easy_setopt(curl, CURLOPT_ERRORBUFFER, errbuf);
  curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, lur_write_mem_cb);
  curl_easy_setopt(curl, CURLOPT_WRITEDATA, resp);

  const char *m = (method != NULL && *method != '\0') ? method : "GET";
  if (strcmp(m, "POST") == 0) {
    const char *payload = body != NULL ? body : "";
    curl_easy_setopt(curl, CURLOPT_POST, 1L);
    curl_easy_setopt(curl, CURLOPT_POSTFIELDS, payload);
    curl_easy_setopt(curl, CURLOPT_POSTFIELDSIZE, (long)strlen(payload));
  } else if (strcmp(m, "PUT") == 0) {
    const char *payload = body != NULL ? body : "";
    curl_easy_setopt(curl, CURLOPT_CUSTOMREQUEST, "PUT");
    curl_easy_setopt(curl, CURLOPT_POSTFIELDS, payload);
    curl_easy_setopt(curl, CURLOPT_POSTFIELDSIZE, (long)strlen(payload));
  } else if (strcmp(m, "GET") != 0) {
    curl_easy_setopt(curl, CURLOPT_CUSTOMREQUEST, m);
  }

  struct curl_slist *header_list = lur_build_headers(headers);
  if (header_list != NULL) {
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, header_list);
  }

  CURLcode rc = curl_easy_perform(curl);
  if (rc != CURLE_OK) {
    resp->status = 0;
    const char *msg = errbuf[0] != '\0' ? errbuf : curl_easy_strerror(rc);
    resp->error = lur_strdup(msg);
  } else {
    long code = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &code);
    resp->status = (int32_t)code;
  }

  if (header_list != NULL) {
    curl_slist_free_all(header_list);
  }
  curl_easy_cleanup(curl);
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
  if (!lur_http_url_valid(url) || dest_path == NULL || *dest_path == '\0') {
    return 0;
  }
  if (lur_mkdirs_for_file(dest_path) != 0) {
    return 0;
  }

  size_t dest_len = strlen(dest_path);
  char *part_path = (char *)malloc(dest_len + 6);
  if (part_path == NULL) {
    return 0;
  }
  memcpy(part_path, dest_path, dest_len);
  memcpy(part_path + dest_len, ".part", 6);

  FILE *fp = fopen(part_path, "wb");
  if (fp == NULL) {
    free(part_path);
    return 0;
  }

  pthread_once(&g_curl_init_once, lur_curl_global_init);

  CURL *curl = curl_easy_init();
  if (curl == NULL) {
    fclose(fp);
    remove(part_path);
    free(part_path);
    return 0;
  }

  long effective_timeout = timeout_ms > 0 ? (long)timeout_ms : 30000L;
  long connect_timeout = effective_timeout < 10000L ? effective_timeout : 10000L;

  curl_easy_setopt(curl, CURLOPT_URL, url);
  curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
  curl_easy_setopt(curl, CURLOPT_FOLLOWLOCATION, 1L);
  curl_easy_setopt(curl, CURLOPT_MAXREDIRS, 10L);
  curl_easy_setopt(curl, CURLOPT_TIMEOUT_MS, effective_timeout);
  curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT_MS, connect_timeout);
  curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, lur_write_file_cb);
  curl_easy_setopt(curl, CURLOPT_WRITEDATA, fp);

  struct curl_slist *header_list = lur_build_headers(headers);
  if (header_list != NULL) {
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, header_list);
  }

  CURLcode rc = curl_easy_perform(curl);
  int32_t status = 0;
  if (rc == CURLE_OK) {
    long code = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &code);
    status = (int32_t)code;
  }

  if (header_list != NULL) {
    curl_slist_free_all(header_list);
  }
  curl_easy_cleanup(curl);

  if (fclose(fp) != 0) {
    remove(part_path);
    free(part_path);
    return 0;
  }

  if (status >= 200 && status < 300) {
    if (rename(part_path, dest_path) != 0) {
      remove(part_path);
      free(part_path);
      return 0;
    }
  } else {
    remove(part_path);
  }

  free(part_path);
  return status;
}
