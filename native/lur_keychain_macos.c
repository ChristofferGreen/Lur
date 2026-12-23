#include "lur_keychain.h"

#include <CoreFoundation/CoreFoundation.h>
#include <Security/Security.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>

typedef struct LurKeychainHandle {
  uint64_t id;
  char *value;
  struct LurKeychainHandle *next;
} LurKeychainHandle;

static pthread_mutex_t g_handle_mutex = PTHREAD_MUTEX_INITIALIZER;
static LurKeychainHandle *g_handles = NULL;
static uint64_t g_next_handle = 1;

static uint64_t lur_handle_insert(char *value) {
  LurKeychainHandle *node = (LurKeychainHandle *)malloc(sizeof(LurKeychainHandle));
  if (node == NULL) {
    free(value);
    return 0;
  }
  pthread_mutex_lock(&g_handle_mutex);
  uint64_t id = g_next_handle++;
  if (g_next_handle == 0) {
    g_next_handle = 1;
  }
  node->id = id;
  node->value = value;
  node->next = g_handles;
  g_handles = node;
  pthread_mutex_unlock(&g_handle_mutex);
  return id;
}

static CFDictionaryRef lur_make_query(const char *service,
                                      const char *account,
                                      int include_return_data) {
  CFStringRef svc = CFStringCreateWithCString(kCFAllocatorDefault, service, kCFStringEncodingUTF8);
  CFStringRef acct = CFStringCreateWithCString(kCFAllocatorDefault, account, kCFStringEncodingUTF8);
  if (svc == NULL || acct == NULL) {
    if (svc != NULL) {
      CFRelease(svc);
    }
    if (acct != NULL) {
      CFRelease(acct);
    }
    return NULL;
  }

  CFDictionaryRef dict = NULL;
  if (include_return_data) {
    const void *keys[] = {
      kSecClass,
      kSecAttrService,
      kSecAttrAccount,
      kSecReturnData,
      kSecMatchLimit,
    };
    const void *values[] = {
      kSecClassGenericPassword,
      svc,
      acct,
      kCFBooleanTrue,
      kSecMatchLimitOne,
    };
    dict = CFDictionaryCreate(kCFAllocatorDefault,
                              keys,
                              values,
                              5,
                              &kCFTypeDictionaryKeyCallBacks,
                              &kCFTypeDictionaryValueCallBacks);
  } else {
    const void *keys[] = {
      kSecClass,
      kSecAttrService,
      kSecAttrAccount,
    };
    const void *values[] = {
      kSecClassGenericPassword,
      svc,
      acct,
    };
    dict = CFDictionaryCreate(kCFAllocatorDefault,
                              keys,
                              values,
                              3,
                              &kCFTypeDictionaryKeyCallBacks,
                              &kCFTypeDictionaryValueCallBacks);
  }

  CFRelease(svc);
  CFRelease(acct);
  return dict;
}

uint64_t lur_keychain_get(const char *service, const char *account) {
  if (service == NULL || *service == '\0' || account == NULL || *account == '\0') {
    return 0;
  }
  CFDictionaryRef query = lur_make_query(service, account, 1);
  if (query == NULL) {
    return 0;
  }

  CFTypeRef result = NULL;
  OSStatus status = SecItemCopyMatching(query, &result);
  CFRelease(query);
  if (status != errSecSuccess || result == NULL) {
    if (result != NULL) {
      CFRelease(result);
    }
    return 0;
  }

  if (CFGetTypeID(result) != CFDataGetTypeID()) {
    CFRelease(result);
    return 0;
  }

  CFDataRef data = (CFDataRef)result;
  CFIndex len = CFDataGetLength(data);
  if (len <= 0) {
    CFRelease(result);
    return 0;
  }

  char *copy = (char *)malloc((size_t)len + 1);
  if (copy == NULL) {
    CFRelease(result);
    return 0;
  }
  CFDataGetBytes(data, CFRangeMake(0, len), (UInt8 *)copy);
  copy[len] = '\0';
  CFRelease(result);

  return lur_handle_insert(copy);
}

const char *lur_keychain_value(uint64_t handle) {
  if (handle == 0) {
    return "";
  }
  const char *out = "";
  pthread_mutex_lock(&g_handle_mutex);
  for (LurKeychainHandle *node = g_handles; node != NULL; node = node->next) {
    if (node->id == handle) {
      out = node->value != NULL ? node->value : "";
      break;
    }
  }
  pthread_mutex_unlock(&g_handle_mutex);
  return out;
}

void lur_keychain_free(uint64_t handle) {
  if (handle == 0) {
    return;
  }
  LurKeychainHandle *victim = NULL;
  pthread_mutex_lock(&g_handle_mutex);
  LurKeychainHandle **link = &g_handles;
  while (*link != NULL) {
    if ((*link)->id == handle) {
      victim = *link;
      *link = victim->next;
      break;
    }
    link = &(*link)->next;
  }
  pthread_mutex_unlock(&g_handle_mutex);

  if (victim != NULL) {
    if (victim->value != NULL) {
      memset(victim->value, 0, strlen(victim->value));
      free(victim->value);
    }
    free(victim);
  }
}

int32_t lur_keychain_set(const char *service, const char *account, const char *secret) {
  if (service == NULL || *service == '\0' || account == NULL || *account == '\0') {
    return 0;
  }
  if (secret == NULL || *secret == '\0') {
    return lur_keychain_delete(service, account);
  }

  CFDictionaryRef query = lur_make_query(service, account, 0);
  if (query == NULL) {
    return 0;
  }

  CFDataRef data = CFDataCreate(kCFAllocatorDefault,
                                (const UInt8 *)secret,
                                (CFIndex)strlen(secret));
  if (data == NULL) {
    CFRelease(query);
    return 0;
  }

  const void *update_keys[] = { kSecValueData };
  const void *update_vals[] = { data };
  CFDictionaryRef update_attrs = CFDictionaryCreate(kCFAllocatorDefault,
                                                    update_keys,
                                                    update_vals,
                                                    1,
                                                    &kCFTypeDictionaryKeyCallBacks,
                                                    &kCFTypeDictionaryValueCallBacks);
  if (update_attrs == NULL) {
    CFRelease(data);
    CFRelease(query);
    return 0;
  }

  OSStatus status = SecItemUpdate(query, update_attrs);
  CFRelease(update_attrs);
  CFRelease(query);

  if (status == errSecItemNotFound) {
    CFStringRef svc = CFStringCreateWithCString(kCFAllocatorDefault, service, kCFStringEncodingUTF8);
    CFStringRef acct = CFStringCreateWithCString(kCFAllocatorDefault, account, kCFStringEncodingUTF8);
    if (svc != NULL && acct != NULL) {
      const void *add_keys[] = {
        kSecClass,
        kSecAttrService,
        kSecAttrAccount,
        kSecValueData,
      };
      const void *add_vals[] = {
        kSecClassGenericPassword,
        svc,
        acct,
        data,
      };
      CFDictionaryRef add_attrs = CFDictionaryCreate(kCFAllocatorDefault,
                                                     add_keys,
                                                     add_vals,
                                                     4,
                                                     &kCFTypeDictionaryKeyCallBacks,
                                                     &kCFTypeDictionaryValueCallBacks);
      if (add_attrs != NULL) {
        status = SecItemAdd(add_attrs, NULL);
        CFRelease(add_attrs);
      } else {
        status = errSecAllocate;
      }
    } else {
      status = errSecAllocate;
    }
    if (svc != NULL) {
      CFRelease(svc);
    }
    if (acct != NULL) {
      CFRelease(acct);
    }
  }

  CFRelease(data);
  return status == errSecSuccess ? 1 : 0;
}

int32_t lur_keychain_delete(const char *service, const char *account) {
  if (service == NULL || *service == '\0' || account == NULL || *account == '\0') {
    return 0;
  }
  CFDictionaryRef query = lur_make_query(service, account, 0);
  if (query == NULL) {
    return 0;
  }
  OSStatus status = SecItemDelete(query);
  CFRelease(query);
  return (status == errSecSuccess || status == errSecItemNotFound) ? 1 : 0;
}

int32_t lur_keychain_is_stub(void) {
  return 0;
}
