const utf8 = new TextEncoder();
export async function unlockKey(password, salt) {
  if (!password) throw Error("Password required");
  const seed = await crypto.subtle.importKey("raw", utf8.encode(password), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey(
    {name: "PBKDF2", hash: "SHA-256", salt, iterations: 600000}, seed,
    {name: "AES-GCM", length: 256}, false, ["encrypt", "decrypt"]);
}

export async function unlock(bytes, password) {
  const key = await unlockKey(password, bytes.slice(0, 16));
  const plain = await crypto.subtle.decrypt({name: "AES-GCM", iv: bytes.slice(16, 28)}, key, bytes.slice(28));
  return JSON.parse(new TextDecoder().decode(plain));
}
