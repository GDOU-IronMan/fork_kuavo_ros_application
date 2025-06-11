#!/usr/bin/env python3
import rospy
import tf2_ros
import tf2_geometry_msgs
import tf_conversions
from geometry_msgs.msg import TransformStamped
import tf

def create_identity_transform(from_frame, to_frame):
    t = TransformStamped()
    t.header.stamp = rospy.Time.now()
    t.header.frame_id = from_frame
    t.child_frame_id = to_frame
    t.transform.translation.x = 0.0
    t.transform.translation.y = 0.0
    t.transform.translation.z = 0.0
    t.transform.rotation.x = 0.0
    t.transform.rotation.y = 0.0
    t.transform.rotation.z = 0.0
    t.transform.rotation.w = 1.0
    return t

def lookup(tf_buffer, from_frame, to_frame, static_broadcaster=None):
    try:
        return tf_buffer.lookup_transform(from_frame, to_frame, rospy.Time(0), rospy.Duration(0.1))
    except (tf2_ros.LookupException, tf2_ros.ConnectivityException, tf2_ros.ExtrapolationException):
        rospy.logwarn_throttle(5.0, f"Could not get transform from {from_frame} to {to_frame}, using identity transform")
        if static_broadcaster:
            t = create_identity_transform(from_frame, to_frame)
            static_broadcaster.sendTransform(t)
        return create_identity_transform(from_frame, to_frame)

def main():
    rospy.init_node('compute_map_to_odom')
    tf_buffer = tf2_ros.Buffer()
    listener = tf2_ros.TransformListener(tf_buffer)
    broadcaster = tf2_ros.TransformBroadcaster()
    static_broadcaster = tf2_ros.StaticTransformBroadcaster()
    rate = rospy.Rate(50)

    while not rospy.is_shutdown():
        try:
            # 1. map -> livox_frame
            tf_map_livox = lookup(tf_buffer, 'map', 'livox_frame', static_broadcaster)

            # 2. base_link -> radar (static, inverse is radar -> base_link)
            tf_base_radar = lookup(tf_buffer, 'base_link', 'radar', static_broadcaster)

            # 3. odom -> base_link
            tf_odom_base = lookup(tf_buffer, 'odom', 'base_link', static_broadcaster)

            # Convert to matrices
            mat_map_livox = tf_conversions.transformations.concatenate_matrices(
                tf_conversions.transformations.translation_matrix([
                    tf_map_livox.transform.translation.x,
                    tf_map_livox.transform.translation.y,
                    tf_map_livox.transform.translation.z]),
                tf_conversions.transformations.quaternion_matrix([
                    tf_map_livox.transform.rotation.x,
                    tf_map_livox.transform.rotation.y,
                    tf_map_livox.transform.rotation.z,
                    tf_map_livox.transform.rotation.w]))

            mat_base_radar = tf_conversions.transformations.concatenate_matrices(
                tf_conversions.transformations.translation_matrix([
                    tf_base_radar.transform.translation.x,
                    tf_base_radar.transform.translation.y,
                    tf_base_radar.transform.translation.z]),
                tf_conversions.transformations.quaternion_matrix([
                    tf_base_radar.transform.rotation.x,
                    tf_base_radar.transform.rotation.y,
                    tf_base_radar.transform.rotation.z,
                    tf_base_radar.transform.rotation.w]))

            mat_odom_base = tf_conversions.transformations.concatenate_matrices(
                tf_conversions.transformations.translation_matrix([
                    tf_odom_base.transform.translation.x,
                    tf_odom_base.transform.translation.y,
                    tf_odom_base.transform.translation.z]),
                tf_conversions.transformations.quaternion_matrix([
                    tf_odom_base.transform.rotation.x,
                    tf_odom_base.transform.rotation.y,
                    tf_odom_base.transform.rotation.z,
                    tf_odom_base.transform.rotation.w]))

            # 计算 base -> livox 的变换（注意是逆）
            mat_base_livox = tf_conversions.transformations.inverse_matrix(mat_base_radar)
            mat_base_odom = tf_conversions.transformations.inverse_matrix(mat_odom_base)

            # T_map_odom = T_map_livox * T_livox_base
            mat_map_odom = mat_map_livox.dot(mat_base_livox).dot(mat_base_odom)

            trans = tf_conversions.transformations.translation_from_matrix(mat_map_odom)
            quat = tf_conversions.transformations.quaternion_from_matrix(mat_map_odom)

            # 发布 map -> odom
            t = TransformStamped()
            t.header.stamp = rospy.Time.now()
            t.header.frame_id = "map"
            t.child_frame_id = "odom"
            t.transform.translation.x = trans[0]
            t.transform.translation.y = trans[1]
            t.transform.translation.z = trans[2]
            t.transform.rotation.x = quat[0]
            t.transform.rotation.y = quat[1]
            t.transform.rotation.z = quat[2]
            t.transform.rotation.w = quat[3]

            broadcaster.sendTransform(t)

        except Exception as e:
            rospy.logwarn_throttle(5.0, f"TF computation error: {e}")

        rate.sleep()

if __name__ == '__main__':
    main()