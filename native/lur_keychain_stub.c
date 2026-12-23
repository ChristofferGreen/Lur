#include "lur_keychain.h"

#include <pthread.h>
#include <stdlib.h>
#include <string.h>

typedef struct LurStubEntry {
  char *service;
  char *account;
  char *secret;
  struct LurStubEntry *next;
} LurStubEntry;

typedef struct LurStubHandle {
  uint64_t id;
  char *value;
  struct LurStubHandle *next;
} LurStubHandle;

static pthread_mutex_t g_stub_mutex = PTHREAD_MUTEX_INITIALIZER;
static LurStubEntry *g_entries = NULL;
static LurStubHandle *g_handles = NULL;
static uint64_t g_next_handle = 1;

static char *lur_stub_strdup(const char *s) {
  if (s == NULL) {
    return NULL;
  }
  size_t n = strlen(s);
  char *copy = (char *)malloc(n + 1);
  if (copy == NULL) {
    return NULL;
  }
  memcpy(copy, s, n + 1);
  return copy;
}

uint64_t lur_keychain_get(const char *service, const char *account) {
  if (service == NULL || *service == '\0' || account == NULL || *account == '\0') {
    return 0;
  }
  uint64_t out = 0;
  pthread_mutex_lock(&g_stub_mutex);
  for (LurStubEntry *entry = g_entries; entry != NULL; entry = entry->next) {
    if (strcmp(entry->service, service) == 0 && strcmp(entry->account, account) == 0) {
      if (entry->secret != NULL && *entry->secret != '\0') {
        LurStubHandle *node = (LurStubHandle *)malloc(sizeof(LurStubHandle));
        char *copy = lur_stub_strdup(entry->secret);
        if (node != NULL && copy != NULL) {
          uint64_t id = g_next_handle++;
          if (g_next_handle == 0) {
            g_next_handle = 1;
          }
          node->id = id;
          node->value = copy;
          node->next = g_handles;
          g_handles = node;
          out = id;
        } else {
          free(copy);
          free(node);
        }
      }
      break;
    }
  }
  pthread_mutex_unlock(&g_stub_mutex);
  return out;
}

const char *lur_keychain_value(uint64_t handle) {
  if (handle == 0) {
    return "";
  }
  const char *out = "";
  pthread_mutex_lock(&g_stub_mutex);
  for (LurStubHandle *node = g_handles; node != NULL; node = node->next) {
    if (node->id == handle) {
      out = node->value != NULL ? node->value : "";
      break;
    }
  }
  pthread_mutex_unlock(&g_stub_mutex);
  return out;
}

void lur_keychain_free(uint64_t handle) {
  if (handle == 0) {
    return;
  }
  LurStubHandle *victim = NULL;
  pthread_mutex_lock(&g_stub_mutex);
  LurStubHandle **link = &g_handles;
  while (*link != NULL) {
    if ((*link)->id == handle) {
      victim = *link;
      *link = victim->next;
      break;
    }
    link = &(*link)->next;
  }
  pthread_mutex_unlock(&g_stub_mutex);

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

  int32_t ok = 0;
  pthread_mutex_lock(&g_stub_mutex);
  for (LurStubEntry *entry = g_entries; entry != NULL; entry = entry->next) {
    if (strcmp(entry->service, service) == 0 && strcmp(entry->account, account) == 0) {
      char *copy = lur_stub_strdup(secret);
      if (copy != NULL) {
        if (entry->secret != NULL) {
          memset(entry->secret, 0, strlen(entry->secret));
          free(entry->secret);
        }
        entry->secret = copy;
        ok = 1;
      }
      pthread_mutex_unlock(&g_stub_mutex);
      return ok;
    }
  }

  LurStubEntry *entry = (LurStubEntry *)malloc(sizeof(LurStubEntry));
  char *svc_copy = lur_stub_strdup(service);
  char *acct_copy = lur_stub_strdup(account);
  char *secret_copy = lur_stub_strdup(secret);
  if (entry != NULL && svc_copy != NULL && acct_copy != NULL && secret_copy != NULL) {
    entry->service = svc_copy;
    entry->account = acct_copy;
    entry->secret = secret_copy;
    entry->next = g_entries;
    g_entries = entry;
    ok = 1;
  } else {
    free(secret_copy);
    free(acct_copy);
    free(svc_copy);
    free(entry);
  }
  pthread_mutex_unlock(&g_stub_mutex);
  return ok;
}

int32_t lur_keychain_delete(const char *service, const char *account) {
  if (service == NULL || *service == '\0' || account == NULL || *account == '\0') {
    return 0;
  }
  pthread_mutex_lock(&g_stub_mutex);
  LurStubEntry **link = &g_entries;
  while (*link != NULL) {
    LurStubEntry *entry = *link;
    if (strcmp(entry->service, service) == 0 && strcmp(entry->account, account) == 0) {
      *link = entry->next;
      if (entry->secret != NULL) {
        memset(entry->secret, 0, strlen(entry->secret));
        free(entry->secret);
      }
      free(entry->account);
      free(entry->service);
      free(entry);
      break;
    }
    link = &entry->next;
  }
  pthread_mutex_unlock(&g_stub_mutex);
  return 1;
}

int32_t lur_keychain_is_stub(void) {
  return 1;
}
