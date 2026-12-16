() => {
    // The original is the master clock. No video or tracking data leaves the page.
    const root = document.querySelector('gradio-app')?.shadowRoot || document;
    const find = (id) => root.querySelector(`#${id} video`);
    let master = null;
    let follower = null;
    let cleanup = () => {};
    let rate = 1;

    function bind() {
        const left = find('mc-compare-source');
        const right = find('mc-compare-output');
        if (left === master && right === follower) return;
        cleanup();
        master = left;
        follower = right;
        if (!left || !right) return;
        right.muted = true;
        // Only the original exposes a timeline, preventing competing controls.
        right.controls = false;
        left.playbackRate = right.playbackRate = rate;
        const listeners = [];
        const on = (target, name, fn) => {
            target.addEventListener(name, fn);
            listeners.push(() => target.removeEventListener(name, fn));
        };
        const align = () => {
            if (right.readyState && Number.isFinite(left.currentTime)) {
                right.currentTime = Math.min(left.currentTime, right.duration || left.currentTime);
            }
        };
        const follow = () => {
            if (!left.paused && right.readyState >= 2) {
                right.play().catch(() => left.pause());
            }
        };
        on(left, 'play', () => { align(); follow(); });
        on(left, 'pause', () => right.pause());
        on(left, 'seeking', () => { right.pause(); align(); });
        on(left, 'seeked', () => { align(); follow(); });
        on(left, 'ratechange', () => { rate = left.playbackRate; right.playbackRate = rate; });
        on(left, 'timeupdate', () => {
            if (Number.isFinite(right.duration) && left.currentTime >= right.duration) {
                left.pause();
                right.pause();
            }
            if (Math.abs(left.currentTime - right.currentTime) > .18) align();
        });
        on(right, 'canplay', () => { align(); follow(); });
        on(left, 'ended', () => right.pause());
        cleanup = () => {
            left.pause(); right.pause();
            listeners.forEach(remove => remove());
        };
        align();
    }

    window.motionCoachPlayback = {
        toggle() {
            bind();
            if (!master || !follower) return;
            if (master.paused) master.play().catch(() => {});
            else master.pause();
        },
        restart() {
            bind();
            if (!master || !follower) return;
            master.pause(); follower.pause();
            master.currentTime = follower.currentTime = 0;
        },
        rate(value) {
            rate = Number(value);
            bind();
            if (master) master.playbackRate = rate;
            if (follower) follower.playbackRate = rate;
        }
    };
    // Gradio can replace media nodes after a sample load or an analysis.
    const observer = new MutationObserver(() => {
        bind();
        if (master && !master.getClientRects().length) {
            master.pause();
            follower?.pause();
        }
    });
    observer.observe(root === document ? document.body : root, {childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'style', 'hidden']});
    bind();
}
