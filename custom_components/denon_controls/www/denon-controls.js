(function denonControls() {
  const tag = "denon-controls";
  if (customElements.get(tag)) return;
  const esc = (s) =>
    String(s ?? "").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
  const icon = (name) => `<ha-icon icon="mdi:${name}"></ha-icon>`;
  const absent = (v) => v == null || v === "unknown" || v === "unavailable";
  const pages = {
    Remote: "remote",
    Sound: "tune-vertical",
    Speakers: "speaker-multiple",
    Profiles: "layers-outline",
    Schedule: "clock-outline",
    System: "cog-outline",
  };
  const profiles = ["Normal", "Movie", "Night", "Quiet night"];
  const clean = (v) => (absent(v) ? "—" : esc(v));
  const choiceLabels = {
    dialogue: "Dialogue enhancer",
    compression: "Dynamic compression",
    dynamic_volume: "Dynamic Volume",
    dynamic_eq: "Dynamic EQ",
    reference: "Reference offset",
    lfc: "Low Frequency Containment",
    containment: "Containment amount",
    cinema: "Cinema EQ",
    spread: "Center spread",
    loudness: "Loudness management",
    display: "Front display",
    hdmi: "HDMI monitor",
    audio: "HDMI audio",
    eco: "Eco mode",
    preset: "Speaker preset",
    sub: "Subwoofer",
    center: "Center",
    surround: "Both surrounds",
    day_profile: "Daytime",
    night_profile: "Nighttime",
  };
  const speakers = [
    ["Front stage", "FL", "C", "FR", "FWL", "FWR"],
    ["Low frequencies", "SW", "SW2", "SW3", "SW4"],
    ["Surround", "SL", "SR", "SBL", "SBR"],
    ["Height", "FHL", "FHR", "RHL", "RHR"],
    ["Overhead", "TFL", "TFR", "TML", "TMR", "TRL", "TRR"],
  ];
  const channels = {
    FL: "Front left",
    FR: "Front right",
    C: "Center",
    FWL: "Front wide left",
    FWR: "Front wide right",
    SW: "Subwoofer 1",
    SW2: "Subwoofer 2",
    SW3: "Subwoofer 3",
    SW4: "Subwoofer 4",
    SL: "Surround left",
    SR: "Surround right",
    SBL: "Back left",
    SBR: "Back right",
    FHL: "Front height left",
    FHR: "Front height right",
    RHL: "Rear height left",
    RHR: "Rear height right",
    TFL: "Top front left",
    TFR: "Top front right",
    TML: "Top middle left",
    TMR: "Top middle right",
    TRL: "Top rear left",
    TRR: "Top rear right",
  };
  const styles = `:host{display:block;container:card / inline-size;--ink:#f2f1ec;--paper:#161a20;--surface:#20252d;--line:#343b44;--orange:#ffab72;--soft:#aab4c1;color-scheme:dark;font:14px/1.4 system-ui,sans-serif}
*{box-sizing:border-box}ha-card{display:block;color:var(--ink);background:var(--paper);overflow:hidden;border:1px solid var(--line);border-radius:20px;box-shadow:none}
header{padding:21px 24px;background:linear-gradient(112deg,#282b30,#1b2028);border-bottom:1px solid var(--line)}
.topline,.brand,.level,label,.actions{display:flex;align-items:center;justify-content:space-between;gap:8px}
.topline b{font-size:17px;font-weight:580;letter-spacing:-.3px}.led{display:inline-block;width:8px;height:8px;border-radius:100%;margin:0 10px 2px 0;background:#85909c}
.lit{background:#75e3b2;box-shadow:0 0 9px #57dbac77}small,.brand span,.lcd span{font-size:10px;font-weight:600;letter-spacing:1.35px;text-transform:uppercase;color:var(--soft)}
.topline small{color:var(--orange)}.readouts{display:grid;grid-template-columns:repeat(4,1fr);margin-top:20px;gap:12px}
.readouts div{min-width:0}.readouts strong{font-weight:550;display:block;font-size:20px;font-variant-numeric:tabular-nums;letter-spacing:-.4px;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.summary header{border:0}.summary .readouts strong{font-size:17px}
.basic{display:grid;grid-template-columns:3.6fr 1fr;gap:18px;margin-top:16px}
.basic button{min-height:46px;font-size:13px;gap:6px}
.basic .adjust{display:grid;grid-template-columns:1.2fr 1fr 1fr}
.adjust button{border-radius:0}
.adjust .target,.basic .muted{color:var(--orange);background:#493429;border-color:#895b39}
.adjust .target{border-radius:12px 0 0 12px;letter-spacing:.6px;font-weight:650;padding:4px;gap:4px}
.adjust button+button{border-left:0}
.adjust button:last-child{border-radius:0 12px 12px 0}
.adjust button:focus-visible{z-index:1}
.readouts .selected small,.readouts .selected strong{color:var(--orange)}
@container (max-width:619px){.basic span{display:none}.basic{gap:14px}.adjust button:not(.target) ha-icon{--mdc-icon-size:23px}}
@container (min-width:620px){.basic .adjust{grid-template-columns:repeat(3,1fr)}}
@container (max-width:305px){.summary header{padding-inline:10px}.basic{gap:12px}.basic .target{font-size:12px}}
main{display:grid;grid-template-columns:295px minmax(0,1fr);gap:26px;align-items:start;padding:22px}
aside{min-width:0;align-self:start;position:sticky;top:10px}
.remote{max-width:302px;margin:auto;border-radius:38px 38px 44px 44px;border:1px solid #525964;padding:23px;background:linear-gradient(110deg,#3b424c 0%,#242932 28%,#20242c 74%,#323843);box-shadow:inset 1px 2px 3px #ffffff18,inset -2px -3px 4px #0005,0 12px 24px #080a0c4d}
.brand{padding:0 2px}.brand b{font-size:18px;letter-spacing:2px}.brand span{margin-right:auto;font-size:9px}
button,input,select{font:inherit;color:inherit;background:#2c333d;border:1px solid #404954;border-radius:10px;min-height:40px;padding:7px;cursor:pointer;max-width:100%}
button{font-weight:550;display:inline-flex;align-items:center;justify-content:center;gap:4px;line-height:1.2}
button:not(:disabled):hover{background:#3a424e;border-color:#637180}button:not(:disabled):active{transform:translateY(1px);background:#454b52}button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--orange);outline-offset:1px}
:disabled{opacity:.42;cursor:default}
ha-icon{--mdc-icon-size:20px;display:inline-flex;width:var(--mdc-icon-size);height:var(--mdc-icon-size)}
.solo span{display:none}.remote button{color:#f2f5fc;font-size:12px;border:1px solid #454c56;background:linear-gradient(#363e49,#292f38);border-radius:13px;box-shadow:0 3px 1px #11141b,0 5px 5px #03030640,inset 0 1px #ffffff0f}
.remote .power{color:#ff9187;border:1px solid #935653;background:#432f36;border-radius:50%;width:43px;height:43px}
.lcd{margin:16px 0 18px;background:#101719;box-shadow:inset 0 2px 5px #0009;border:1px solid #434c53;padding:10px 13px;border-radius:9px;display:flex;justify-content:space-between;gap:8px;align-items:center;color:#a6e2d5}
.lcd strong,.lcd span{font-family:ui-monospace,monospace;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.lcd span{color:#9dbeba;letter-spacing:0;font-size:11px}
.quick,.three,.remote-bottom,.rockers{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.quick button{color:var(--orange)}.three,.rockers{grid-template-columns:repeat(3,1fr);margin-top:13px}
.remote .three ha-icon{--mdc-icon-size:15px}
.dpad{margin:20px auto 16px;display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:repeat(3,1fr);width:min(202px,100%);aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,#15181e 28%,#333b46 31%,#2c343e 60%,#242933 68%);box-shadow:inset 0 2px 3px #ffffff20,inset 0 -3px 3px #101318,0 4px 5px #0006;border:1px solid #545b66;padding:6px}
.dpad button{border:0;background:none;box-shadow:none;border-radius:50%;padding:0}.dpad ha-icon{--mdc-icon-size:29px}
.dpad button:first-child{grid-column:2}.dpad button:nth-child(2){grid-column:1}.dpad button:last-child{grid-column:2}.dpad .center{background:linear-gradient(#ffbd8b,#ed955e);box-shadow:0 3px 2px #090a0d;color:#181b20;font-size:15px;font-weight:750}
.dpad .center:hover:not(:disabled){background:#ffd1b2}
.rockers{margin:20px 0;gap:14px}.rockers>div{display:grid;text-align:center;align-content:space-between;gap:2px;border-radius:22px;overflow:hidden;background:#15191f;box-shadow:0 2px 2px #0e1217}
.rockers button{min-height:44px;border-radius:22px 22px 6px 6px;box-shadow:none}.rockers button:last-child{border-radius:6px 6px 22px 22px}.rockers small{padding:3px}
.rockers .mid{background:none;box-shadow:none;overflow:visible}.mid button,.mid button:last-child{border-radius:14px;min-height:46px;flex-direction:column;box-shadow:0 3px 1px #11141b}.mid button.muted{color:var(--orange)}
.remote-bottom{grid-template-columns:1fr 1fr}.remote-bottom button{border-radius:20px}
/* Full card */
.full .topline b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:18px}
.full .topline small{display:flex;align-items:center;gap:7px;letter-spacing:1px;flex-shrink:0}
.full .topline .led{margin:0;width:7px;height:7px}
.full .topline .live{color:#8ce5c0}
.full .readouts{font-variant-numeric:tabular-nums;gap:14px}
.full .readouts small{display:flex;gap:6px;align-items:center;letter-spacing:1px}
.full .readouts ha-icon{--mdc-icon-size:16px}
.full .readouts strong{font-size:19px}
@container card (min-width:850px){
  .full header{display:grid;grid-template-columns:1.45fr 4fr;align-items:center;gap:22px}
  .full .topline{display:grid;gap:6px;min-width:0}
  .full .readouts{margin:0;gap:0;grid-template-columns:1.2fr .85fr 1fr 1fr}
  .full .readouts div{border-left:1px solid #ffffff1a;padding-inline:clamp(12px,2cqw,26px) 2px}
}
article{min-width:0;container:controls / inline-size}
.tabs{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:4px;background:#101419;border-radius:14px;padding:5px}
.tabs button{background:transparent;gap:7px;padding:6px 3px;font-size:13px;border:0;color:var(--soft);min-height:44px}
.tabs button[aria-pressed=true],button.accent,.presets .chosen{background:#493429;color:#ffbe8e}
.tabs [data-page=Remote]{display:none}
.profiles{margin-top:14px;grid-template-columns:repeat(4,minmax(0,1fr))}
.profile-action{display:flex;align-items:center;gap:14px;margin-top:12px}
.profile-action p{margin:0;flex:1}
.profile-action button{padding:9px 16px}
.schedule-status{display:grid;grid-template-columns:1fr minmax(0,1.35fr);gap:8px 12px;margin:12px 0 0;font-size:13px;font-variant-numeric:tabular-nums}
.schedule-status dt{color:var(--soft)}.schedule-status dd{margin:0;text-align:right;overflow-wrap:anywhere}
.schedule-status dd:first-of-type{font-weight:600;color:var(--orange)}.schedule-status dd.verified{color:#75e3b2}
section{margin-top:14px;padding:16px;border:1px solid var(--line);border-radius:16px;background:var(--surface);min-width:0}
h3{margin:0 0 10px;font-size:15px;letter-spacing:-.15px;font-weight:600;display:flex;align-items:center;gap:9px}
h3 ha-icon{color:var(--orange);--mdc-icon-size:19px}
label{border-top:1px solid var(--line);padding:8px 0;min-height:52px;color:#d9dfe6}
label:last-child{padding-bottom:0}
label span{min-width:0;overflow-wrap:anywhere}
select,input{font-size:14px;background:#161b22;padding:7px 10px}
select{width:46%;min-width:104px;text-overflow:ellipsis}
select[data-key=source],select[data-key=sound_mode]{width:60%}
input{max-width:120px;width:42%;min-width:85px}
input[type=time]{width:135px;max-width:55%}
.actions{margin-top:12px;flex-wrap:wrap}.actions+label{margin-top:12px}
.actions button{flex:1;min-width:63px;font-size:13px}
.level{padding:4px 0}.level button{width:50px}
.level strong{font-size:25px;font-weight:550;color:var(--orange);font-variant-numeric:tabular-nums}
.presets{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin-top:14px}
.presets button{padding-inline:3px;font-size:13px}
.presets .chosen{border-color:#895b39}
.presets ha-icon{--mdc-icon-size:16px}
.phone-volume,.disclosure{display:none}
@container controls (min-width:318px) and (max-width:603px){
  .times{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
  .times label{display:grid;grid-template-columns:minmax(0,1fr);padding-bottom:0}
  .times input{width:100%;max-width:none;min-width:0;padding-inline:5px}
}
.rockers small{display:grid;gap:2px}
.rockers strong{font-size:13px;color:var(--ink);letter-spacing:0;text-transform:none;font-variant-numeric:tabular-nums}
p{font-size:13px;color:var(--soft);margin:13px 0;line-height:1.55}.hint,[role=alert]:not(:empty){margin:0;padding:10px 18px;background:#392c23;color:#ffc49a;font-size:13px}
[role=alert]:not(:empty){background:#482a2e;color:#ffc1ba}
@container controls (min-width:604px){
  .pair{display:grid;gap:0 14px;grid-template-columns:repeat(2,minmax(0,1fr))}
  .pair label{font-size:13px}
  .fields{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
  .fields label{display:grid;grid-template-rows:1fr auto;align-items:end;grid-template-columns:minmax(0,1fr);padding-bottom:0;font-size:13px}
  .fields select{width:100%}
}
@container controls (max-width:603px){
  nav.tabs button{flex-direction:column;gap:4px;font-size:12px}
  section.fold{padding:0}
  .fold h3{display:none}
  .disclosure{display:flex;width:100%;justify-content:flex-start;background:none;border:0;gap:9px;min-height:54px;padding:12px 14px;font-size:15px}
  .disclosure ha-icon:first-child{color:var(--orange)}
  .disclosure ha-icon:last-child{margin-left:auto;color:var(--soft)}
  .disclosure[aria-expanded=true] ha-icon:last-child{transform:rotate(180deg)}
  .disclosure+div{padding:0 14px 14px}
  .disclosure[aria-expanded=false]+div{display:none}
}
@container controls (max-width:430px){
  section{padding:14px}
  label{font-size:13px}
  .profiles{grid-template-columns:repeat(2,minmax(0,1fr))}
  .profile-action{display:grid;gap:8px}
  .actions button,.presets button{font-size:12px}
  .actions button{min-width:90px;padding:6px 4px}
  .actions ha-icon{--mdc-icon-size:16px}
}
@container controls (max-width:300px){
  .presets{grid-template-columns:1fr 1fr}
  .schedule-status{grid-template-columns:minmax(0,1fr);gap:1px}
  .schedule-status dd{text-align:left;margin-bottom:8px}
}
@container card (max-width:745px){
  main{display:flex;flex-direction:column;align-items:stretch;gap:14px;padding:13px}
  article{order:-1}.tabs [data-page=Remote]{display:flex}
  nav.tabs{grid-template-columns:repeat(3,minmax(0,1fr))}
  nav.tabs button{flex-direction:row;font-size:13px;gap:5px}
  nav.tabs ha-icon{--mdc-icon-size:17px}
  aside,.mobile-remote .panel{display:none}.mobile-remote aside{display:block;position:static;align-self:stretch}
  .phone-volume{display:flex;border-top:1px solid var(--line);padding-top:12px;margin-top:0}
  .actions.phone-volume button{min-height:44px;min-width:44px}
  .phone-volume button:nth-child(2){flex:1.55}
  .phone-volume .muted{color:var(--orange)}
  header{padding:15px 16px}.topline b{font-size:15px}.readouts{margin-top:12px}.readouts strong{font-size:16px}
}
@container card (min-width:630px) and (max-width:745px){
  nav.tabs{grid-template-columns:repeat(6,minmax(0,1fr))}
  nav.tabs button{flex-direction:column}
}
@container card (max-width:480px){
  .readouts{grid-template-columns:1fr 1fr;gap:9px}.topline small{letter-spacing:.6px}
  .full .readouts{gap:12px}
  .full .readouts strong{font-size:17px}
}
@container card (max-width:354px){
  nav.tabs button{font-size:12px;flex-direction:column}
  .disclosure{font-size:14px}.remote{padding:16px}.remote button{padding-inline:3px}
  .rockers{gap:7px}.brand span{display:none}
  .full .readouts small{font-size:9px}
}
`;
  class DenonControls extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this.page = "Sound";
      this.profile = 0;
      this.expanded = new Set();
      this.shadowRoot.addEventListener("click", (e) => this.clickKey(e));
      this.shadowRoot.addEventListener("change", (e) => this.changeKey(e));
      this.shadowRoot.addEventListener("focusout", () =>
        setTimeout(() => {
          if (this.deferred) this.render();
        }, 0),
      );
    }
    static getStubConfig(hass) {
      return {
        entity:
          Object.values(hass.states).find((s) => s.attributes.denon_player)
            ?.attributes.denon_player || "media_player.receiver",
        layout: "full",
      };
    }
    setConfig(config) {
      if (!config.entity?.startsWith("media_player."))
        throw Error("Choose the Denon main zone in entity.");
      if (config.entity !== this.config?.entity) this.adjustSub = false;
      this.config = config;
      this.previous = null;
      if (this._hass) this.hass = this._hass;
    }
    getCardSize() {
      return this.config?.layout === "summary" ? 4 : 12;
    }
    set hass(hass) {
      this._hass = hass;
      if (!this.config) return;
      const player = hass.states[this.config.entity];
      const entities = Object.fromEntries(
        Object.values(hass.states)
          .filter((s) => s.attributes.denon_player === this.config.entity)
          .map((s) => [s.attributes.denon_control, s]),
      );
      if (
        this.previous &&
        player === this.player &&
        Object.keys(entities).length === Object.keys(this.entities).length &&
        Object.keys(entities).every((k) => entities[k] === this.entities[k])
      )
        return;
      this.previous = true;
      this.entities = entities;
      this.player = player;
      this.on = ["on", "playing", "idle", "paused", "buffering"].includes(
        player?.state,
      );
      this.render();
    }
    state(k) {
      return this.entities[k]?.state;
    }
    value(k, unit = "") {
      const v = this.state(k);
      return absent(v)
        ? "—"
        : `${esc(v)}${unit}${this.entities[k].attributes.unconfirmed ? "*" : ""}`;
    }
    disabled(k) {
      if ((k === "bass_up" || k === "bass_down") && !this.on) return true;
      if (k.startsWith("av:"))
        return (
          !this.player ||
          absent(this.player.state) ||
          (k !== "av:power" && !this.on)
        );
      return (
        !this.entities[k] ||
        this.state(k) === "unavailable" ||
        (k === "refresh" && this.state("feedback") !== "Live")
      );
    }
    button(k, label, ico = "", cls = "") {
      return `<button type="button" class="${cls}" data-key="${k}" aria-label="${esc(label)}" title="${esc(label)}" ${this.disabled(k) ? "disabled" : ""}>${ico ? icon(ico) : ""}<span>${esc(label)}</span></button>`;
    }
    async run(id, domain, service, data = {}) {
      try {
        await this._hass.callService(domain, service, {
          entity_id: id,
          ...data,
        });
      } catch (e) {
        const err = this.shadowRoot.querySelector("[role=alert]");
        if (err) {
          err.textContent =
            e.message || "Home Assistant could not apply the command.";
          setTimeout(() => {
            err.textContent = "";
          }, 7000);
        }
      }
    }
    clickKey(e) {
      const b = e.target.closest?.("button");
      if (!b || b.disabled) return;
      if (b.classList.contains("target")) {
        this.adjustSub = !this.adjustSub;
        this.render(true);
        this.shadowRoot.querySelector(".target").focus({ preventScroll: true });
        return;
      }
      if (b.dataset.expand) {
        const name = b.dataset.expand;
        if (this.expanded.has(name)) this.expanded.delete(name);
        else this.expanded.add(name);
        b.setAttribute("aria-expanded", String(this.expanded.has(name)));
        return;
      }
      if (b.dataset.page || b.dataset.profile) {
        const keyboard = b.matches(":focus-visible");
        const attr = b.dataset.page ? "page" : "profile";
        if (attr === "page") this.page = b.dataset.page;
        else this.profile = Number(b.dataset.profile);
        this.render(true);
        if (keyboard) {
          this.shadowRoot.querySelector(`[data-${attr}="${b.dataset[attr]}"]`).focus({ preventScroll: true });
        }
        return;
      }
      const k = b.dataset.key;
      if (!k || this.disabled(k)) return;
      if (k.startsWith("av:")) {
        const service = k.slice(3);
        if (service === "mute")
          return this.run(this.config.entity, "media_player", "volume_mute", {
            is_volume_muted: !this.player.attributes.is_volume_muted,
          });
        return this.run(
          this.config.entity,
          "media_player",
          service === "power" ? (this.on ? "turn_off" : "turn_on") : service,
        );
      }
      if (
        k.startsWith("quick_") &&
        !window.confirm(
          "Recall Quick Select " +
            k.slice(-1) +
            "? The input and master volume may change.",
        )
      )
        return;
      if (k === "scheduled")
        return this.run(
          this.entities[k].entity_id,
          "switch",
          this.state(k) === "on" ? "turn_off" : "turn_on",
        );
      return this.run(this.entities[k].entity_id, "button", "press");
    }
    changeKey(e) {
      const field = e.target,
        k = field.dataset.key;
      if (!k || field.disabled || !field.value || !field.checkValidity())
        return;
      if (k === "source" || k === "sound_mode")
        return this.run(this.config.entity, "media_player", `select_${k}`, {
          [k]: field.value,
        });
      if (this.disabled(k)) return;
      if (
        ["preset", "hdmi", "audio"].includes(k) &&
        !window.confirm(
          "Change " +
            choiceLabels[k] +
            "? Playback or the picture may be interrupted.",
        )
      ) {
        this.render(true);
        return;
      }
      const id = this.entities[k].entity_id,
        domain = id.split(".")[0];
      if (domain === "select")
        return this.run(id, domain, "select_option", { option: field.value });
      if (domain === "time")
        return this.run(id, domain, "set_value", {
          time: field.value.slice(0, 5) + ":00",
        });
      return this.run(id, domain, "set_value", { value: Number(field.value) });
    }
    select(
      k,
      label = choiceLabels[k],
      list = this.entities[k]?.attributes.options || [],
      v = this.state(k),
    ) {
      const disabled =
        k === "source" || k === "sound_mode"
          ? !this.on || !list.length
          : this.disabled(k);
      const unconfirmed = this.entities[k]?.attributes.unconfirmed;
      return `<label><span>${esc(label)}${unconfirmed ? " *" : ""}</span><select data-key="${k}" ${disabled ? "disabled" : ""}>
      ${list.includes(v) ? "" : '<option value="" disabled selected>—</option>'}${list.map((x) => `<option value="${esc(x)}" ${x === v ? "selected" : ""}>${esc(x)}</option>`).join("")}</select></label>`;
    }
    input(k, label, time = false) {
      const v = this.state(k),
        sleep = k === "sleep";
      return `<label><span>${esc(label)}${this.entities[k]?.attributes.unconfirmed ? " *" : ""}</span><input aria-label="${esc(label)}" data-key="${k}" ${time ? 'type="time" step="60"' : `type="number" min="${sleep ? 0 : -12}" max="${sleep ? 119 : 12}" step="${sleep ? 1 : 0.5}"`} ${this.disabled(k) ? "disabled" : ""} placeholder="—" value="${absent(v) ? "" : esc(time ? v.slice(0, 5) : v)}"></label>`;
    }
    basicControls() {
      const b = this.button.bind(this);
      const muted = this.on && this.player.attributes.is_volume_muted;
      const sub = this.adjustSub;
      const change = sub ? "Switch to master volume" : "Switch to subwoofer level";
      const available = !this.disabled("bass_down") && !this.disabled("bass_up");
      return `<div class="basic" role="group" aria-label="Receiver controls">
        <div class="adjust" role="group" aria-label="${sub ? "Subwoofer level" : "Master volume"}">
          <button type="button" class="target" aria-label="${change}" title="${change}" ${!this.on || (!sub && !available) ? "disabled" : ""}>
            ${icon("swap-horizontal")}${sub ? "SUB" : "VOL"}
          </button>
          ${sub ? b("bass_down", "Less bass", "minus") : b("av:volume_down", "Volume down", "minus")}
          ${sub ? b("bass_up", "More bass", "plus") : b("av:volume_up", "Volume up", "plus")}
        </div>
        ${b("av:mute", muted ? "Unmute" : "Mute", muted ? "volume-off" : "volume-mute", muted ? "muted" : "")}
      </div>`;
    }
    volume() {
      const level = this.player.attributes.volume_level;
      // The Denon integration exposes absolute receiver level divided by 100.
      return this.on && Number.isFinite(level) ? +(level * 100).toFixed(1) : "—";
    }
    header() {
      const a = this.player.attributes;
      const summary = this.config.layout === "summary";
      const selected = summary && this.on && (this.adjustSub ? "Subwoofer" : "Volume");
      const feedback = this.state("feedback");
      const title = esc(this.config.title || a.friendly_name || "Denon AVR");
      const led = `<i class="led ${this.on ? "lit" : ""}"></i>`;
      const topline = summary
        ? `<b>${led}${title}</b><small>${clean(feedback)}</small>`
        : `<b title="${title}">${title}</b><small class="${feedback === "Live" ? "live" : ""}">${led}${clean(feedback)}</small>`;
      const readings = [
        ["Input", this.on ? clean(a.source) : "Standby", "video-input-hdmi"],
        ["Volume", this.on && a.is_volume_muted ? "Muted" : this.volume(), a.is_volume_muted ? "volume-off" : "volume-high"],
        ["Subwoofer", this.value("SW", " dB"), "speaker"],
        ["Schedule", this.state("scheduled") === "on" ? this.value("period") : "Off", "clock-outline"],
      ];
      return `<header><div class="topline">${topline}</div>
        <div class="readouts">${readings.map(([n, v, ico]) =>
          `<div class="${n === selected ? "selected" : ""}"><small>${summary ? "" : icon(ico)}${n}</small><strong>${v}</strong></div>`,
        ).join("")}</div>${summary ? this.basicControls() : ""}</header>`;
    }
    remote() {
      const b = this.button.bind(this),
        a = this.player.attributes;
      return `<aside><div class="remote">
        <div class="brand"><b>DENON</b><span>Main zone</span>${b("av:power", this.on ? "Power off" : "Power on", "power", "power solo")}</div>
        <div class="lcd"><strong>${this.on ? clean(a.source) : "Standby"}</strong><span>${this.on ? clean(a.sound_mode) : "Main zone"}</span></div>
        <div class="quick">${[1, 2, 3, 4].map((n) => b("quick_" + n, "Q" + n)).join("")}</div>
        <div class="three">${b("info", "Info")}${b("options", "Option")}${b("setup", "Setup")}</div>
        <div class="dpad">${["up", "left", "enter", "right", "down"].map((k) => b(k, k === "enter" ? "OK" : k, k === "enter" ? "" : "chevron-" + k, k === "enter" ? "center" : "solo")).join("")}</div>
        <div class="three">${b("back", "Back", "arrow-u-left-top")}${b("channel_menu", "Levels")}${b("close_setup", "Exit")}</div>
        <div class="rockers"><div>${b("bass_up", "More bass", "plus", "solo")}<small>Bass<strong>${this.value("SW", " dB")}</strong></small>${b("bass_down", "Less bass", "minus", "solo")}</div>
          <div class="mid">${b("av:mute", a.is_volume_muted ? "Unmute" : "Mute", a.is_volume_muted ? "volume-off" : "volume-mute", a.is_volume_muted ? "muted" : "")}${b("cycle_display", "Dim")}</div>
          <div>${b("av:volume_up", "Volume up", "plus", "solo")}<small>Vol<strong>${this.volume()}</strong></small>${b("av:volume_down", "Volume down", "minus", "solo")}</div></div>
        <div class="remote-bottom">${b("center_down", "Center −")}${b("center_up", "Center +")}</div>
      </div></aside>`;
    }
    scheduleStatus() {
      const status = this.state("schedule_status");
      if (absent(status)) return "<p>Schedule status unavailable</p>";
      const a = this.entities.schedule_status.attributes;
      const feedback = this.state("feedback");
      const connection = { Live: "Live (Telnet)", "Send only": "Send only (HTTP)" };
      const format = new Intl.DateTimeFormat(this._hass.language, {
        timeZone: this._hass.config?.time_zone,
        month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
        second: "2-digit",
      });
      const time = (stamp) => stamp && format.format(new Date(stamp));
      const rows = [
        ["Schedule status", status],
        ["Receiver feedback", connection[feedback] || feedback],
        ["Profile due", this.state("period")],
        ["Last trigger", a.last_trigger],
        ["Last applied", a.last_applied && `${a.last_applied_profile} · ${time(a.last_applied)}`],
        ["Manual adjustment", time(a.last_manual_adjustment)],
        ["Confirmed settings", a.total ? `${a.confirmed.length} / ${a.total}` : null],
        ["Outstanding", a.outstanding?.map((k) => channels[k] || choiceLabels[k] || k).join(", ")],
        ["Next retry", time(a.next_retry)],
        ["Next transition", time(a.next_transition)],
        ["Last error", a.last_error],
      ];
      return `<dl class="schedule-status">${rows
        .filter(([, v]) => v)
        .map(([label, v]) =>
          `<dt>${label}</dt><dd class="${v === "Verified" ? "verified" : ""}">${clean(v)}</dd>`,
        ).join("")}</dl>`;
    }
    panel() {
      const b = this.button.bind(this),
        a = this.player.attributes;
      const group = (title, body, ico) =>
        `<section><h3>${ico ? icon(ico) : ""}${title}</h3>${body}</section>`;
      // Narrow panels use disclosure buttons. Wide panels show every field.
      const fold = (id, title, body, ico) => {
        const heading = icon(ico) + title;
        return `<section class="fold">
          <h3>${heading}</h3>
          <button type="button" class="disclosure" data-expand="${id}" aria-controls="${id}" aria-expanded="${this.expanded.has(id)}">${heading}${icon("chevron-down")}</button>
          <div id="${id}">${body}</div>
        </section>`;
      };
      const selects = (keys) =>
        keys
          .split(" ")
          .map((k) => this.select(k))
          .join("");
      const row = (s) => `<div class="actions">${s}</div>`;
      if (this.page === "Speakers")
        return `<p>Channel offsets in dB. Use 0.5 dB steps. A dash means no reading. Set only channels in your layout.</p><div class="pair">${speakers.map(([title, ...keys], i) => fold("speakers-" + i, title, keys.map((k) => this.input(k, channels[k])).join(""), "speaker-multiple")).join("")}</div>`;
      if (this.page === "Schedule")
        return (
          group(
            "Automatic profiles",
            row(
              b(
                "scheduled",
                this.state("scheduled") === "on" ? "Enabled" : "Disabled",
                this.state("scheduled") === "on"
                  ? "toggle-switch"
                  : "toggle-switch-off-outline",
                "accent",
              ) + b("apply_schedule", "Apply now", "clock-check-outline"),
            ) + selects("day_profile night_profile"),
            "clock-check-outline",
          ) +
          `<div class="pair">${["weekday", "weekend"].map((k, i) => group(i ? "Weekend" : "Weekdays", '<div class="times">' + this.input(k + "_start", "Day starts", true) + this.input(k + "_end", "Night starts", true) + "</div>", "calendar-range")).join("")}</div>
          <p>Home Assistant local time. Equal times mean night all day.</p>` +
          group("Schedule activity", this.scheduleStatus(), "history") +
          "<p>Restarts and standby under 60 seconds preserve manual changes unless a transition was missed. Input changes, longer standby and schedule edits reapply the due profile.</p>"
        );
      if (this.page === "Profiles") {
        const p = this.profile;
        const settings = (keys) => keys.split(" ").map((k) =>
          this.select("profile_" + p + "_" + k, choiceLabels[k]),
        ).join("");
        return `<div class="tabs profiles" role="group" aria-label="Edit profile">${profiles.map((x, i) => `<button data-profile="${i}" aria-pressed="${i === p}">${x}</button>`).join("")}</div>
          <div class="profile-action"><p>Edits save automatically. Keep leaves that setting unchanged.</p>
          ${b("apply_" + p, "Apply " + profiles[p], "check", "accent")}</div>
          <div class="pair">
            ${group("Levels & dialogue", settings("sub center surround dialogue compression"), "tune-vertical")}
            ${group("Audyssey & display", settings("dynamic_volume dynamic_eq lfc containment display"), "equalizer")}
          </div>`;
      }
      if (this.page === "System")
        return (
          '<div class="pair">' + group("Output", selects("hdmi audio preset"), "video-input-hdmi") +
          group(
            "Display & power",
            selects("display eco") +
              this.input("sleep", "Sleep minutes · 0 cancels"), "power",
          ) + "</div>" +
          group(
            "Lip sync",
            `<p>Audio delay · ${this.value("delay", " ms")}</p>` +
              row(
                b("delay_down", "Less delay", "minus") +
                  b("delay_up", "More delay", "plus"),
              ),
            "timer-outline",
          ) +
          row(b("refresh", "Refresh receiver", "refresh"))
        );
      const trim = this.state("SW");
      const preset = (key, db) => b(key, db.replace("-", "−") + " dB", "",
        !absent(trim) && Number(trim) === Number(db) ? "chosen" : "");
      const volume = `<div class="actions phone-volume">
        ${b("av:volume_down", "Volume down", "volume-minus", "solo")}
        ${b("av:mute", a.is_volume_muted ? "Unmute" : "Mute", a.is_volume_muted ? "volume-off" : "volume-mute", a.is_volume_muted ? "muted" : "")}
        ${b("av:volume_up", "Volume up", "volume-plus", "solo")}
      </div>`;
      return (
        '<div class="pair">' +
        group(
          "Playback",
          this.select("source", "Input", a.source_list || [], a.source) +
            this.select("sound_mode", "Sound mode", a.sound_mode_list || [], a.sound_mode) +
            volume,
          "play-circle-outline",
        ) +
        group(
          "Subwoofer",
          `<div class="level">${b("bass_down", "Less bass", "minus", "solo")}<strong>${this.value("SW", " dB")}</strong>${b("bass_up", "More bass", "plus", "solo")}</div>
          <div class="presets">${preset("bass_quiet", "-6")}${preset("bass_reduced", "-3")}${preset("bass_normal", "0")}${b("apply_schedule", "Auto", "clock-outline")}</div>`,
          "speaker",
        ) +
        fold(
          "dialogue", "Dialogue & dynamics",
          this.input("C", "Center · dB") + selects("dialogue compression dynamic_volume"),
          "account-voice",
        ) +
        fold("audyssey", "Audyssey", selects("dynamic_eq reference lfc containment"), "equalizer") +
        "</div>" +
        fold("surround", "Surround", `<div class="fields">${selects("cinema spread loudness")}</div>`, "surround-sound")
      );
    }
    render(force = false) {
      if (!this.player || !this.entities?.feedback) {
        this.shadowRoot.innerHTML = `<ha-card style="padding:18px">Select a configured Denon AVR Controls main zone. Check <code>${esc(this.config?.entity)}</code> in the card settings.</ha-card>`;
        return;
      }
      const focus = this.shadowRoot.activeElement;
      if (!force && focus?.matches("select,input")) {
        this.deferred = true;
        return;
      }
      this.deferred = false;
      const summary = this.config.layout === "summary";
      const pending = Object.values(this.entities).some(
        (s) => s.attributes.unconfirmed,
      );
      const hint =
        this.on && (pending || this.state("feedback") === "Send only")
          ? this.state("feedback") === "Live"
            ? '<p class="hint">* Awaiting receiver confirmation.</p>'
            : '<p class="hint">* Sent without confirmation. Enable Telnet in the Denon AVR integration for live values.</p>'
          : "";
      this.shadowRoot.innerHTML = `<style>${styles}</style><ha-card class="${summary ? "summary" : "full"}">${this.header()}<div role="alert"></div>${hint}${
        summary
          ? ""
          : `
        <main class="${this.page === "Remote" ? "mobile-remote" : ""}">${this.remote()}
        <article><nav class="tabs" aria-label="Receiver controls">${Object.entries(pages).map(([x, ico]) => `<button data-page="${x}" aria-pressed="${x === this.page}">${icon(ico)}${x}</button>`).join("")}</nav>
        <div class="panel">${this.panel()}</div></article></main>`
      }</ha-card>`;
    }
  }
  customElements.define(tag, DenonControls);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: tag,
    name: "Denon AVR Controls",
    description: "Receiver controls, remote and listening profiles.",
  });
})();
