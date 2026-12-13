FeatureScript 3149;
import(path : "onshape/std/common.fs", version : "3149.0");

// =====================================================================================
//  Tern masthead wind sensor - head, rev C   (https://github.com/lassenj/windsensor)
//  Licence: CERN-OHL-P-2.0.  Units: mm.  Z = spindle axis (up), +X = forward (bow),
//  rod runs aft-down from the head to the base at 30 deg.  z = 0: top face of the body.
//  Rev C: E73 (nRF52840) module on a vertical carrier PCB-04 in the widened lower body.
//  Hubs, bearings and magnets as rev B (drawing set TF-WS-001 .. -011).
// =====================================================================================

// ---- body (P-01) ----
const BODY_R = 6.0;          // upper body / hubs
const LOW_R = 8.5;           // rev C lower body (E73 carrier)
const WALL = 1.2;
const CONE_Z0 = -9.0;        // start of the 45 deg transition (outside and inside)
const BODY_BOT = -36.5;
const CAV_FLOOR = -35.0;
const DISC_CAV_R = 4.8;
const STOP_R = 4.2;
const CAVITY_TOP = -4.0;
const PCB_TOP = -5.65;
const PCB_BOT = -6.45;
const PCB_R = 4.6;
const TUBE_R = 2.0;
const TUBE_ID_R = 1.25;
const TUBE_BOT = -3.5;
const TUBE_TOP = 29.0;
const WIRECH_X = 3.5;
const ROD_ANG = 30.0;        // deg below horizontal, aft
const JOINT_Z = -28.0;       // rod axis meets the body axis
const SOCK_R = 5.5;
const SOCK_END = 27.5;       // socket length along the rod from the joint
const RODBORE_R = 4.05;
const RODBORE_S0 = 9.7;      // rod end (outside the lower cavity)
const RODPASS_R = 3.0;
const ROD_R = 4.0;
const ROD_ID_R = 3.0;
const VENT_Z = -32.0;
const VENT_R = 1.5;
// ---- carrier PCB-04 with E73 (purchased / electronics) ----
const CAR_W = 13.6;
const CAR_T = 0.8;
const CAR_TOP = -11.5;
const CAR_LEN = 23.0;
const E73_W = 13.0;
const E73_L = 18.0;
const E73_T = 2.0;
// ---- vane (P-02) ----
const WASHER_T = 0.8;
const VANE_TOP = 15.0;
const BORE_R = 2.3;
const SLEEVE_R = 2.75;
const SLEEVE_ID_R = 2.0;
const SLEEVE_L = 4.0;
const VS1 = 5.1;
const VS2 = 11.0;
const RING_R = 5.0;
const RING_ID_R = 2.5;
const RING_Z0 = 1.3;
const RING_Z1 = 4.3;
const BOOM_Z = 2.3;
const BOOM_R = 1.5;
const BOOM_X0 = -108.0;
const CWBOOM_X1 = 26.0;
const CW_X0 = 26.0;
const CW_X1 = 39.0;
const CW_R = 5.0;
const CW_Z = 5.8;
const BRASS_X0 = 27.0;
const BRASS_R = 4.0;
const FIN_X0 = -109.0;
const FIN_X1 = -67.0;
const FIN_T = 1.2;
const FIN_TOP = 30.8;
// ---- cup rotor (P-03) ----
const CUP_BOT = 16.0;
const CUP_TOP = 33.4;
const CS1 = 16.0;
const CS2 = 24.5;
const CBORE_TOP = 28.5;
const JEWEL_R = 1.5;
const JEWEL_Z0 = 30.4;
const JEWEL_Z1 = 31.9;
const ARM_Z = 26.0;
const ARM_R = 1.25;
const ARM_R0 = 5.0;
const CUP_RAD = 34.0;        // cup centre radius
const CUP_SR = 9.0;          // cup outer sphere radius
const CUP_WALL = 0.8;
const SMAG_Z = 22.5;
const SMAG_X0 = 3.55;
const SMAG_X1 = 5.55;
const SMAG_R = 1.0;
const SMAG_HOLE_X1 = 6.5;

function tPt(x is number, y is number, z is number) returns Vector
{
    return vector(x, y, z) * millimeter;
}

function tRodPt(s is number, off is number) returns Vector
{
    // point on the rod axis at distance s from the joint; off = shift along the rod normal (in XZ)
    const c = cos(ROD_ANG * degree);
    const sn = sin(ROD_ANG * degree);
    return tPt(-c * s - sn * off, 0, JOINT_Z - sn * s + c * off);
}

function tCyl(context is Context, id is Id, a is Vector, b is Vector, r is number)
{
    fCylinder(context, id, { "bottomCenter" : a, "topCenter" : b, "radius" : r * millimeter });
}

function tZcyl(context is Context, id is Id, r is number, z0 is number, z1 is number)
{
    tCyl(context, id, tPt(0, 0, z0), tPt(0, 0, z1), r);
}

function tZcone(context is Context, id is Id, r0 is number, z0 is number, r1 is number, z1 is number)
{
    fCone(context, id, { "bottomCenter" : tPt(0, 0, z0), "topCenter" : tPt(0, 0, z1),
                "bottomRadius" : r0 * millimeter, "topRadius" : r1 * millimeter });
}

function tBox(context is Context, id is Id, x0 is number, y0 is number, z0 is number, x1 is number, y1 is number, z1 is number)
{
    fCuboid(context, id, { "corner1" : tPt(x0, y0, z0), "corner2" : tPt(x1, y1, z1) });
}

function tZring(context is Context, id is Id, ri is number, ro is number, z0 is number, z1 is number)
{
    tZcyl(context, id + "o", ro, z0, z1);
    tZcyl(context, id + "i", ri, z0 - 1, z1 + 1);
    tSubtract(context, id + "s", qCreatedBy(id + "o", EntityType.BODY), qCreatedBy(id + "i", EntityType.BODY));
}

function tUnite(context is Context, id is Id, bodies is Query)
{
    opBoolean(context, id, { "tools" : bodies, "operationType" : BooleanOperationType.UNION });
}

function tSubtract(context is Context, id is Id, target is Query, tools is Query)
{
    opBoolean(context, id, { "targets" : target, "tools" : tools, "operationType" : BooleanOperationType.SUBTRACTION });
}

function tFinish(context is Context, q is Query, name is string, c is Color)
{
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.NAME, "value" : name });
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.APPEARANCE, "value" : c });
}

// ------------------------------------------------------------------------------------
// Each part: solids under id + "o" (united), cutting tools under id + "t" (subtracted).
function tSolid(context is Context, id is Id) returns Query
{
    const q = qCreatedBy(id + "o", EntityType.BODY);
    tUnite(context, id + "u", q);
    tSubtract(context, id + "c", q, qCreatedBy(id + "t", EntityType.BODY));
    return qCreatedBy(id + "o", EntityType.BODY);
}

function tBody(context is Context, id is Id)
{
    const o = id + "o";
    const t = id + "t";
    // outer: upper cylinder, 45 deg cone, lower cylinder, rod socket
    tZcyl(context, o + "up", BODY_R, CONE_Z0 - 0.01, 0);
    tZcone(context, o + "cone", LOW_R, CONE_Z0 - (LOW_R - BODY_R), BODY_R, CONE_Z0);
    tZcyl(context, o + "low", LOW_R, BODY_BOT, CONE_Z0 - (LOW_R - BODY_R) + 0.01);
    tCyl(context, o + "sock", tRodPt(0, 0), tRodPt(SOCK_END, 0), SOCK_R);
    // inner: tube seat, wire channel and slot, PCB stop, disc cavity, cone, lower cavity, rod bore, passage, vent
    tZcyl(context, t + "tube", TUBE_R, TUBE_BOT, 0.5);
    tCyl(context, t + "wch", tPt(WIRECH_X, 0, -4.5), tPt(WIRECH_X, 0, -2.5), 0.6);
    tBox(context, t + "slot", 0.3, -0.3, -3.2, 3.9, 0.3, -2.0);
    tZcyl(context, t + "stop", STOP_R, PCB_TOP - 0.01, CAVITY_TOP);
    tZcyl(context, t + "disc", DISC_CAV_R, CONE_Z0, PCB_TOP);
    const lowR = LOW_R - WALL;
    tZcone(context, t + "icone", lowR, CONE_Z0 - (lowR - DISC_CAV_R), DISC_CAV_R, CONE_Z0 + 0.01);
    tZcyl(context, t + "cav", lowR, CAV_FLOOR, CONE_Z0 - (lowR - DISC_CAV_R) + 0.01);
    tCyl(context, t + "rbore", tRodPt(RODBORE_S0, 0), tRodPt(SOCK_END + 1, 0), RODBORE_R);
    tCyl(context, t + "pass", tRodPt(-1, 0), tRodPt(RODBORE_S0 + 0.5, 0), RODPASS_R);
    tCyl(context, t + "vent", tPt(0, 5, VENT_Z), tPt(0, LOW_R + 1, VENT_Z), VENT_R);
    tFinish(context, tSolid(context, id), "P-01 Body (rev C)", color(0.92, 0.92, 0.88));
}

function tVane(context is Context, id is Id)
{
    const o = id + "o";
    const t = id + "t";
    tZcyl(context, o + "hub", BODY_R, WASHER_T, VANE_TOP);
    tCyl(context, o + "boom", tPt(BOOM_X0, 0, BOOM_Z), tPt(-BODY_R + 0.2, 0, BOOM_Z), BOOM_R);
    tCyl(context, o + "cwb", tPt(BODY_R - 0.2, 0, BOOM_Z), tPt(CWBOOM_X1 + 0.2, 0, BOOM_Z), BOOM_R);
    tCyl(context, o + "hold", tPt(CW_X0, 0, CW_Z), tPt(CW_X1, 0, CW_Z), CW_R);
    tBox(context, o + "fin", FIN_X0, -FIN_T / 2, WASHER_T, FIN_X1, FIN_T / 2, FIN_TOP);
    tZcyl(context, t + "ring", RING_R, RING_Z0, RING_Z1);
    tZcyl(context, t + "bore", BORE_R, WASHER_T - 1, VANE_TOP + 1);
    tZcyl(context, t + "sl", SLEEVE_R, VS1, VANE_TOP + 1);
    tCyl(context, t + "brass", tPt(BRASS_X0, 0, CW_Z), tPt(CW_X1 + 1, 0, CW_Z), BRASS_R + 0.1);
    tFinish(context, tSolid(context, id), "P-02 Vane", color(0.15, 0.40, 0.75));
}

function tCup(context is Context, id is Id)
{
    // one hemispherical cup at +X, opening towards -Y (rotation CCW seen from above), plus its arm
    fSphere(context, id + "so", { "center" : tPt(CUP_RAD, 0, ARM_Z), "radius" : CUP_SR * millimeter });
    fSphere(context, id + "si", { "center" : tPt(CUP_RAD, 0, ARM_Z), "radius" : (CUP_SR - CUP_WALL) * millimeter });
    tBox(context, id + "half", CUP_RAD - CUP_SR - 1, -CUP_SR - 1, ARM_Z - CUP_SR - 1, CUP_RAD + CUP_SR + 1, 0.01, ARM_Z + CUP_SR + 1);
    tSubtract(context, id + "sh", qCreatedBy(id + "so", EntityType.BODY),
            qUnion([qCreatedBy(id + "si", EntityType.BODY), qCreatedBy(id + "half", EntityType.BODY)]));
    tCyl(context, id + "arm", tPt(ARM_R0, 0, ARM_Z), tPt(CUP_RAD - CUP_SR + 0.6, 0, ARM_Z), ARM_R);
}

function tCups(context is Context, id is Id)
{
    const o = id + "o";
    const t = id + "t";
    tZcyl(context, o + "hub", BODY_R, CUP_BOT, CUP_TOP);
    tCup(context, o + "c0");
    opPattern(context, o + "pat", { "entities" : qCreatedBy(o + "c0", EntityType.BODY),
                "transforms" : [rotationAround(line(tPt(0, 0, 0), vector(0, 0, 1)), 120 * degree),
                        rotationAround(line(tPt(0, 0, 0), vector(0, 0, 1)), 240 * degree)],
                "instanceNames" : ["c1", "c2"] });
    tZcyl(context, t + "bore", BORE_R, CUP_BOT - 1, JEWEL_Z0);
    tZcyl(context, t + "jw", JEWEL_R, JEWEL_Z0 - 0.01, JEWEL_Z1);
    tZcyl(context, t + "sl", SLEEVE_R, CUP_BOT - 1, CBORE_TOP);
    tCyl(context, t + "mag", tPt(SMAG_X0, 0, SMAG_Z), tPt(SMAG_HOLE_X1, 0, SMAG_Z), SMAG_R);
    tFinish(context, tSolid(context, id), "P-03 Cup rotor", color(0.95, 0.55, 0.10));
}

function tPurchased(context is Context, id is Id)
{
    const steel = color(0.65, 0.67, 0.70);
    const magnet = color(0.30, 0.30, 0.33);
    const igus = color(0.85, 0.75, 0.25);
    const pcb = color(0.10, 0.45, 0.20);
    tZring(context, id + "tube", TUBE_ID_R, TUBE_R, TUBE_BOT, TUBE_TOP);
    tFinish(context, qCreatedBy(id + "tube", EntityType.BODY), "Spindle tube 4x2.5x32.5", steel);
    tZcyl(context, id + "pin" + "o" + "c", TUBE_ID_R, 26.0, 29.9);
    tZcone(context, id + "pin" + "o" + "tip", TUBE_ID_R, 29.9, 0.05, 31.0);
    tFinish(context, tSolid(context, id + "pin"), "Pivot pin 2.5", steel);
    tZcyl(context, id + "jewel", JEWEL_R, JEWEL_Z0, JEWEL_Z1);
    tFinish(context, qCreatedBy(id + "jewel", EntityType.BODY), "Jewel 3x1.5", color(0.6, 0.75, 0.95));
    const sl = [VS1, VS2, CS1, CS2];
    for (var k = 0; k < 4; k += 1)
    {
        const sid = id + ("sl" ~ toString(k));
        tZring(context, sid, SLEEVE_ID_R, SLEEVE_R, sl[k], sl[k] + SLEEVE_L);
        tFinish(context, qCreatedBy(sid, EntityType.BODY), "Sleeve 4x5.5x4 #" ~ toString(k + 1), igus);
    }
    tZring(context, id + "washer", 2.1, 4.0, 0, WASHER_T);
    tFinish(context, qCreatedBy(id + "washer", EntityType.BODY), "Thrust washer", igus);
    tZring(context, id + "ring", RING_ID_R, RING_R, RING_Z0, RING_Z1);
    tFinish(context, qCreatedBy(id + "ring", EntityType.BODY), "Ring magnet 10x5x3", magnet);
    tCyl(context, id + "smag", tPt(SMAG_X0, 0, SMAG_Z), tPt(SMAG_X1, 0, SMAG_Z), SMAG_R);
    tFinish(context, qCreatedBy(id + "smag", EntityType.BODY), "Speed magnet 2x2", magnet);
    tCyl(context, id + "brass", tPt(BRASS_X0, 0, CW_Z), tPt(CW_X1, 0, CW_Z), BRASS_R);
    tFinish(context, qCreatedBy(id + "brass", EntityType.BODY), "Brass counterweight 8x12", color(0.80, 0.65, 0.25));
    tZcyl(context, id + "disc", PCB_R, PCB_BOT, PCB_TOP);
    tFinish(context, qCreatedBy(id + "disc", EntityType.BODY), "PCB-01 sensor disc", pcb);
    tBox(context, id + "tmag", -1.45, -0.8, PCB_TOP, 1.45, 0.8, PCB_TOP + 1.45);
    tFinish(context, qCreatedBy(id + "tmag", EntityType.BODY), "TMAG5273", magnet);
    tBox(context, id + "strip", -0.55, -1.0, 20.9, -0.15, 1.0, 24.1);
    tFinish(context, qCreatedBy(id + "strip", EntityType.BODY), "PCB-02 Hall strip", pcb);
    tBox(context, id + "drv", -0.15, -0.55, 21.8, 0.25, 0.55, 23.2);
    tFinish(context, qCreatedBy(id + "drv", EntityType.BODY), "DRV5032", magnet);
    tBox(context, id + "car", -CAR_W / 2, -1.6, CAR_TOP - CAR_LEN, CAR_W / 2, -1.6 + CAR_T, CAR_TOP);
    tFinish(context, qCreatedBy(id + "car", EntityType.BODY), "PCB-04 E73 carrier", pcb);
    tBox(context, id + "e73", -E73_W / 2, -0.8, CAR_TOP - E73_L, E73_W / 2, -0.8 + E73_T, CAR_TOP);
    tFinish(context, qCreatedBy(id + "e73", EntityType.BODY), "E73-2G4M08S1C (antenna end up)", color(0.75, 0.75, 0.78));
    tCyl(context, id + "rodo", tRodPt(RODBORE_S0, 0), tRodPt(RODBORE_S0 + 150, 0), ROD_R);
    tCyl(context, id + "rodi", tRodPt(RODBORE_S0 - 1, 0), tRodPt(RODBORE_S0 + 151, 0), ROD_ID_R);
    tSubtract(context, id + "rods", qCreatedBy(id + "rodo", EntityType.BODY), qCreatedBy(id + "rodi", EntityType.BODY));
    tFinish(context, qCreatedBy(id + "rodo", EntityType.BODY), "Mast rod 8x6 (shown 150)", color(0.12, 0.12, 0.12));
}

annotation { "Feature Type Name" : "Tern head", "Feature Type Description" : "Tern wind sensor head, rev C" }
export const ternHead = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Printed parts", "Default" : true }
        definition.printed is boolean;

        annotation { "Name" : "Purchased parts and electronics", "Default" : true }
        definition.purchased is boolean;
    }
    {
        if (definition.printed)
        {
            tBody(context, id + "body");
            tVane(context, id + "vane");
            tCups(context, id + "cups");
        }
        if (definition.purchased)
            tPurchased(context, id + "buy");
    });
