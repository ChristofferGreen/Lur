#ifndef LUR_KEYCHAIN_H
#define LUR_KEYCHAIN_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// Reads a generic password secret from the keychain.
// Returns 0 if not found or on error, else an opaque non-zero handle holding
// the UTF-8 secret that must be freed with lur_keychain_free().
uint64_t lur_keychain_get(const char *service, const char *account);

// Returns the NUL-terminated UTF-8 secret string associated with handle,
// or "" if handle is invalid.
const char *lur_keychain_value(uint64_t handle);

// Releases the handle returned by lur_keychain_get(). Safe to call with 0.
void lur_keychain_free(uint64_t handle);

// Stores or updates a generic password secret in the keychain.
// If secret is NULL or empty, deletes the entry.
// Returns 1 on success, 0 on failure.
int32_t lur_keychain_set(const char *service, const char *account, const char *secret);

// Deletes a generic password secret from the keychain.
// Returns 1 on success or if the entry did not exist, 0 on error.
int32_t lur_keychain_delete(const char *service, const char *account);

// Returns 0 when backed by macOS Keychain, 1 when backed by the headless stub.
int32_t lur_keychain_is_stub(void);

#ifdef __cplusplus
}
#endif

#endif // LUR_KEYCHAIN_H
