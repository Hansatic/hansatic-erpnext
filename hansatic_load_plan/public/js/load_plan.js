// "Plan load" button on Quotation, Sales Order and Delivery Note.
//
// Opens hansatic.com/odoo/pane?src=erpnext as a popup (inside the click, so
// pop-up blockers allow it), saves the document if it has unsaved changes,
// reads its items as CSV through hansatic_load_plan.api.cargo and hands them to
// the pane. When the user saves a plan there, the pane sends the link back and
// api.save_plan stores it on the document with a timeline comment.
// Messages: { hs: 1, type, ... }, the same handshake as the Odoo module.

(function () {
	const DEFAULT_ORIGIN = "https://hansatic.com";
	const API = "hansatic_load_plan.api.";
	let origin = DEFAULT_ORIGIN;
	let originLoaded = false;
	let s = null; // { win, frm, cargo, ready, sent }

	function loadOrigin() {
		if (originLoaded) return;
		originLoaded = true;
		frappe.call({ method: API + "get_origin", type: "GET" }).then((r) => {
			const o = String((r && r.message) || DEFAULT_ORIGIN).replace(/\/+$/, "");
			origin = /^https?:\/\/[^/\s]+$/.test(o) ? o : DEFAULT_ORIGIN;
		});
	}

	function paneUrl() {
		const local = /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin);
		const locale = String((frappe.boot && frappe.boot.lang) || "en").replace("_", "-");
		return `${origin}/odoo/pane${local ? ".html" : ""}?src=erpnext&locale=${encodeURIComponent(locale)}`;
	}

	function sendHost() {
		if (!s || !s.win || s.win.closed || !s.ready || !s.cargo || s.sent) return;
		s.sent = true;
		s.win.postMessage({ hs: 1, type: "host", hostData: s.cargo }, origin);
	}

	async function savePlan(id, payload) {
		const { win, frm } = s;
		let ok = false;
		try {
			await frappe.call({
				method: API + "save_plan",
				args: { doctype: frm.doctype, name: frm.docname, payload: JSON.stringify(payload) },
			});
			ok = true;
		} catch (e) {
			ok = false;
		}
		if (win && !win.closed) win.postMessage({ hs: 1, type: "written", id, ok }, origin);
		if (ok && cur_frm === frm) frm.reload_doc();
	}

	window.addEventListener("message", (e) => {
		if (!s || !s.win || e.source !== s.win || e.origin !== origin) return;
		const m = e.data;
		if (!m || m.hs !== 1 || typeof m.type !== "string") return;
		if (m.type === "paneReady") {
			s.ready = true;
			sendHost();
		} else if (m.type === "planSaved" && m.payload && typeof m.payload === "object") {
			savePlan(m.id, m.payload);
		}
	});

	async function planLoad(frm) {
		const win = window.open(paneUrl(), "hansatic_load_plan", "popup,width=1280,height=860");
		if (!win) {
			frappe.show_alert({ message: __("Allow pop-ups for this site to open the load planner."), indicator: "orange" });
			return;
		}
		s = { win, frm, cargo: null, ready: false, sent: false };
		const state = s;
		try {
			if (frm.is_dirty() && frm.doc.docstatus === 0) await frm.save();
			const r = await frappe.call({ method: API + "cargo", args: { doctype: frm.doctype, name: frm.docname } });
			state.cargo = r.message;
		} catch (e) {
			state.cargo = { csv: "", sourceRef: frm.docname };
		} finally {
			sendHost();
		}
	}

	function setup(frm) {
		loadOrigin();
		if (frm.is_new()) return;
		frm.add_custom_button(__("Plan load"), () => planLoad(frm));
		if (frm.doc.hansatic_plan_url) {
			frm.add_custom_button(__("Open load plan"), () => window.open(frm.doc.hansatic_plan_url, "_blank", "noopener"), __("View"));
		}
	}

	["Quotation", "Sales Order", "Delivery Note"].forEach((dt) => frappe.ui.form.on(dt, { refresh: setup }));
})();
