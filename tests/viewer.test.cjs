const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

class Video extends EventTarget {
    constructor(duration = 16) {
        super(); this.currentTime = 0; this.duration = duration;
        this.readyState = 4; this.paused = true; this.playbackRate = 1;
        this.controls = true;
    }
    play() { this.paused = false; this.dispatchEvent(new Event('play')); return Promise.resolve(); }
    pause() { if (!this.paused) { this.paused = true; this.dispatchEvent(new Event('pause')); } }
    getClientRects() { return [1]; }
    emit(type) { this.dispatchEvent(new Event(type)); }
}
function setup() {
    const nodes = {left: new Video(), right: new Video()};
    let changed;
    const document = {body: {}, querySelector(selector) {
        if (selector === 'gradio-app') return null;
        return selector.includes('source') ? nodes.left : nodes.right;
    }};
    const window = {};
    const context = vm.createContext({document, window, MutationObserver: class {
        constructor(fn) { changed = fn; } observe() {}
    }});
    vm.runInContext('(' + fs.readFileSync('viewer.js', 'utf8') + ')()', context);
    return {nodes, control: window.motionCoachPlayback, changed: () => changed()};
}
test('master playback, seeking, rate and restart update the follower', () => {
    const {nodes: {left, right}, control} = setup();
    control.toggle(); assert.equal(left.paused, false); assert.equal(right.paused, false);
    left.currentTime = 8; left.emit('seeking'); assert.equal(right.currentTime, 8);
    left.emit('seeked'); assert.equal(right.paused, false);
    control.rate(.5); assert.equal(left.playbackRate, .5); assert.equal(right.playbackRate, .5);
    left.currentTime = 9; left.emit('timeupdate'); assert.equal(right.currentTime, 9);
    control.toggle(); assert.equal(left.paused, true); assert.equal(right.paused, true);
    control.restart(); assert.equal(left.currentTime, 0); assert.equal(right.currentTime, 0);
});
test('playback stops at the shorter analyzed duration', () => {
    const {nodes: {left, right}, control} = setup();
    right.duration = 5; control.toggle(); left.currentTime = 6; left.emit('timeupdate');
    assert.equal(left.paused, true); assert.equal(right.paused, true); assert.equal(right.currentTime, 5);
});
test('replacing media stops old playback and rebinds synchronization', () => {
    const {nodes, control, changed} = setup();
    const oldLeft = nodes.left, oldRight = nodes.right;
    control.toggle(); nodes.left = new Video(); nodes.right = new Video(); changed();
    assert.equal(oldLeft.paused, true); assert.equal(oldRight.paused, true);
    control.toggle(); assert.equal(nodes.right.paused, false);
    oldLeft.currentTime = 12; oldLeft.emit('timeupdate'); assert.equal(nodes.right.currentTime, 0);
});
test('leaving comparison pauses hidden media', () => {
    const {nodes, control, changed} = setup();
    control.toggle(); nodes.left.getClientRects = () => []; changed();
    assert.equal(nodes.left.paused, true); assert.equal(nodes.right.paused, true);
});
