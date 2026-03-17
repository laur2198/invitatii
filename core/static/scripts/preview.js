document.addEventListener("DOMContentLoaded", () => {
  const toggles = document.querySelectorAll(".device-toggle input[name='device']");
  if (!toggles.length) {
    return;
  }

  const body = document.body;
  let manualSelection = false;

  const readBreakpoint = (value, fallback) => {
    const parsed = parseInt(value, 10);
    return Number.isNaN(parsed) ? fallback : parsed;
  };

  const breakpoints = {
    mobile: readBreakpoint(body.dataset.previewMobileMax, 600),
    tablet: readBreakpoint(body.dataset.previewTabletMax, 1024),
  };

  const setDevice = (value) => {
    if (!value) return;
    body.dataset.previewDevice = value;
  };

  const pickDeviceForWidth = (width) => {
    if (width <= breakpoints.mobile) return "mobile";
    if (width <= breakpoints.tablet) return "tablet";
    return "desktop";
  };

  const syncRadio = (value) => {
    const target = document.querySelector(`.device-toggle input[name='device'][value='${value}']`);
    if (target) {
      target.checked = true;
    }
  };

  const applyDevice = (value, { updateRadio = true } = {}) => {
    setDevice(value);
    if (updateRadio) {
      syncRadio(value);
    }
  };

  const preferredInitial = body.dataset.previewInitialDevice;
  const initialDevice = preferredInitial || pickDeviceForWidth(window.innerWidth);
  applyDevice(initialDevice);

  toggles.forEach((input) => {
    input.addEventListener("change", () => {
      manualSelection = true;
      applyDevice(input.value, { updateRadio: false });
    });
  });

  window.addEventListener("resize", () => {
    if (manualSelection) return;
    applyDevice(pickDeviceForWidth(window.innerWidth));
  });
});
