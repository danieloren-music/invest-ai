self.addEventListener("push", (event) => {
  const payload = event.data ? event.data.json() : {};
  const options = {
    body: payload.body || "Portfolio Pulse has a market update.",
    tag: payload.id || "portfolio-pulse",
    renotify: false,
    data: { url: payload.url || "/" }
  };
  event.waitUntil(
    self.registration.showNotification(payload.title || "Portfolio Pulse AI", options)
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const requested = new URL(event.notification.data?.url || "/", self.location.origin);
  const destination = requested.origin === self.location.origin
    ? requested
    : new URL("/", self.location.origin);
  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true }).then((windows) => {
      const current = windows.find((window) => window.url.startsWith(self.location.origin));
      if (current) {
        current.navigate(destination.href);
        return current.focus();
      }
      return clients.openWindow(destination.href);
    })
  );
});
