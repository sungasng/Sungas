// Patch 0088: "How to" button -- opens the Sungas Academy lesson(s) tagged for this screen.
(function () {
	const cache = {};
	function lessons(screen) {
		if (!cache[screen]) {
			cache[screen] = frappe
				.xcall("sungas.training.help_for", { screen })
				.catch(() => []);
		}
		return cache[screen];
	}
	function pick(list) {
		if (list.length === 1) return window.open(list[0].url, "_blank");
		const d = new frappe.ui.Dialog({ title: __("How to") });
		d.$body.html(
			list
				.map(
					(l) =>
						`<p><a href="${l.url}" target="_blank">${frappe.utils.escape_html(l.title)}</a>` +
						(l.has_video ? ` <span class="text-muted">(${__("video")})</span>` : "") +
						"</p>"
				)
				.join("") +
				`<p class="text-muted small"><a href="${list[0].url.startsWith("/lms") ? "/lms/courses" : "/courses"}" target="_blank">${__("All training courses")}</a></p>`
		);
		d.show();
	}
	$(document).on("form-refresh", function (e, frm) {
		if (!frm || !frm.doctype) return;
		lessons(frm.doctype).then((list) => {
			if (list && list.length) frm.add_custom_button(__("How to"), () => pick(list));
		});
	});
	function posButton() {
		const route = frappe.get_route ? frappe.get_route() : [];
		const on = route && route[0] === "posapp";
		let btn = document.getElementById("sungas-howto-pos");
		if (!on) return btn && btn.remove();
		lessons("posapp").then((list) => {
			if (!list || !list.length || document.getElementById("sungas-howto-pos")) return;
			btn = document.createElement("button");
			btn.id = "sungas-howto-pos";
			btn.className = "btn btn-default btn-sm";
			btn.textContent = __("How to");
			btn.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:1030;border-radius:20px;box-shadow:0 2px 8px rgba(0,0,0,.2)";
			btn.onclick = () => pick(list);
			document.body.appendChild(btn);
		});
	}
	$(document).on("page-change", posButton);
	$(posButton);
})();
