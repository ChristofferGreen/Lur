#ifndef LUR_HTTP_H
#define LUR_HTTP_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// Synchronous, thread-safe HTTP request.
// Returns an opaque non-zero handle that must be freed with lur_http_resp_free().
// Returns 0 only if memory allocation fails.
uint64_t lur_http_request(const char *method,
                          const char *url,
                          const char *headers,
                          const char *body,
                          int32_t timeout_ms);

int32_t lur_http_resp_status(uint64_t handle);
const char *lur_http_resp_body(uint64_t handle);
const char *lur_http_resp_error(uint64_t handle);
void lur_http_resp_free(uint64_t handle);

// Synchronous, thread-safe HTTP file download.
// Returns the HTTP status code (200 on success, 0 on transport/IO error,
// or the configured missing status such as 404 when running against fixtures).
int32_t lur_http_download(const char *url,
                          const char *headers,
                          const char *dest_path,
                          int32_t timeout_ms);

#ifdef __cplusplus
}
#endif

#endif // LUR_HTTP_H
