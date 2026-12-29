//
// Generated file, do not edit! Created by opp_msgtool 6.4 from src/MacFrame.msg.
//

// Disable warnings about unused variables, empty switch stmts, etc:
#ifdef _MSC_VER
#  pragma warning(disable:4101)
#  pragma warning(disable:4065)
#endif

#if defined(__clang__)
#  pragma clang diagnostic ignored "-Wshadow"
#  pragma clang diagnostic ignored "-Wconversion"
#  pragma clang diagnostic ignored "-Wunused-parameter"
#  pragma clang diagnostic ignored "-Wc++98-compat"
#  pragma clang diagnostic ignored "-Wunreachable-code-break"
#  pragma clang diagnostic ignored "-Wold-style-cast"
#elif defined(__GNUC__)
#  pragma GCC diagnostic ignored "-Wshadow"
#  pragma GCC diagnostic ignored "-Wconversion"
#  pragma GCC diagnostic ignored "-Wunused-parameter"
#  pragma GCC diagnostic ignored "-Wold-style-cast"
#  pragma GCC diagnostic ignored "-Wsuggest-attribute=noreturn"
#  pragma GCC diagnostic ignored "-Wfloat-conversion"
#endif

#include <iostream>
#include <sstream>
#include <memory>
#include <type_traits>
#include "MacFrame_m.h"

namespace omnetpp {

// Template pack/unpack rules. They are declared *after* a1l type-specific pack functions for multiple reasons.
// They are in the omnetpp namespace, to allow them to be found by argument-dependent lookup via the cCommBuffer argument

// Packing/unpacking an std::vector
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::vector<T,A>& v)
{
    int n = v.size();
    doParsimPacking(buffer, n);
    for (int i = 0; i < n; i++)
        doParsimPacking(buffer, v[i]);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::vector<T,A>& v)
{
    int n;
    doParsimUnpacking(buffer, n);
    v.resize(n);
    for (int i = 0; i < n; i++)
        doParsimUnpacking(buffer, v[i]);
}

// Packing/unpacking an std::list
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::list<T,A>& l)
{
    doParsimPacking(buffer, (int)l.size());
    for (typename std::list<T,A>::const_iterator it = l.begin(); it != l.end(); ++it)
        doParsimPacking(buffer, (T&)*it);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::list<T,A>& l)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        l.push_back(T());
        doParsimUnpacking(buffer, l.back());
    }
}

// Packing/unpacking an std::set
template<typename T, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::set<T,Tr,A>& s)
{
    doParsimPacking(buffer, (int)s.size());
    for (typename std::set<T,Tr,A>::const_iterator it = s.begin(); it != s.end(); ++it)
        doParsimPacking(buffer, *it);
}

template<typename T, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::set<T,Tr,A>& s)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        T x;
        doParsimUnpacking(buffer, x);
        s.insert(x);
    }
}

// Packing/unpacking an std::map
template<typename K, typename V, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::map<K,V,Tr,A>& m)
{
    doParsimPacking(buffer, (int)m.size());
    for (typename std::map<K,V,Tr,A>::const_iterator it = m.begin(); it != m.end(); ++it) {
        doParsimPacking(buffer, it->first);
        doParsimPacking(buffer, it->second);
    }
}

template<typename K, typename V, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::map<K,V,Tr,A>& m)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        K k; V v;
        doParsimUnpacking(buffer, k);
        doParsimUnpacking(buffer, v);
        m[k] = v;
    }
}

// Default pack/unpack function for arrays
template<typename T>
void doParsimArrayPacking(omnetpp::cCommBuffer *b, const T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimPacking(b, t[i]);
}

template<typename T>
void doParsimArrayUnpacking(omnetpp::cCommBuffer *b, T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimUnpacking(b, t[i]);
}

// Default rule to prevent compiler from choosing base class' doParsimPacking() function
template<typename T>
void doParsimPacking(omnetpp::cCommBuffer *, const T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimPacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

template<typename T>
void doParsimUnpacking(omnetpp::cCommBuffer *, T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimUnpacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

}  // namespace omnetpp


template<typename T>
std::string toStringIfPrintable(const T& t) {
    if constexpr (omnetpp::internal::is_printable<T>::value) {
        std::ostringstream os;
        os << t;
        return os.str();
    }
    return omnetpp::cClassDescriptor::UNPRINTABLE;
}

template<typename T>
bool fromStringIfExtractable(T& t, const char *s) {
    if constexpr (omnetpp::internal::is_extractable<T>::value) {
        std::istringstream is(s);
        is >> t;
        return true;
    }
    return false;
}

namespace csmacd_aloha {

Register_Enum(csmacd_aloha::MacSignalType, (csmacd_aloha::MacSignalType::DATA_START, csmacd_aloha::MacSignalType::DATA_END, csmacd_aloha::MacSignalType::JAM_START, csmacd_aloha::MacSignalType::JAM_END, csmacd_aloha::MacSignalType::ACK));

Register_Class(MacFrame)

MacFrame::MacFrame(const char *name, short kind) : ::omnetpp::cPacket(name, kind)
{
}

MacFrame::MacFrame(const MacFrame& other) : ::omnetpp::cPacket(other)
{
    copy(other);
}

MacFrame::~MacFrame()
{
}

MacFrame& MacFrame::operator=(const MacFrame& other)
{
    if (this == &other) return *this;
    ::omnetpp::cPacket::operator=(other);
    copy(other);
    return *this;
}

void MacFrame::copy(const MacFrame& other)
{
    this->signalType = other.signalType;
    this->srcId = other.srcId;
    this->txId = other.txId;
    this->frameDuration = other.frameDuration;
}

void MacFrame::parsimPack(omnetpp::cCommBuffer *b) const
{
    ::omnetpp::cPacket::parsimPack(b);
    doParsimPacking(b,this->signalType);
    doParsimPacking(b,this->srcId);
    doParsimPacking(b,this->txId);
    doParsimPacking(b,this->frameDuration);
}

void MacFrame::parsimUnpack(omnetpp::cCommBuffer *b)
{
    ::omnetpp::cPacket::parsimUnpack(b);
    doParsimUnpacking(b,this->signalType);
    doParsimUnpacking(b,this->srcId);
    doParsimUnpacking(b,this->txId);
    doParsimUnpacking(b,this->frameDuration);
}

int MacFrame::getSignalType() const
{
    return this->signalType;
}

void MacFrame::setSignalType(int signalType)
{
    this->signalType = signalType;
}

int MacFrame::getSrcId() const
{
    return this->srcId;
}

void MacFrame::setSrcId(int srcId)
{
    this->srcId = srcId;
}

long MacFrame::getTxId() const
{
    return this->txId;
}

void MacFrame::setTxId(long txId)
{
    this->txId = txId;
}

::omnetpp::simtime_t MacFrame::getFrameDuration() const
{
    return this->frameDuration;
}

void MacFrame::setFrameDuration(::omnetpp::simtime_t frameDuration)
{
    this->frameDuration = frameDuration;
}

class MacFrameDescriptor : public omnetpp::cClassDescriptor
{
  private:
    mutable const char **propertyNames;
    enum FieldConstants {
        FIELD_signalType,
        FIELD_srcId,
        FIELD_txId,
        FIELD_frameDuration,
    };
  public:
    MacFrameDescriptor();
    virtual ~MacFrameDescriptor();

    virtual bool doesSupport(omnetpp::cObject *obj) const override;
    virtual const char **getPropertyNames() const override;
    virtual const char *getProperty(const char *propertyName) const override;
    virtual std::string getValueAsString(omnetpp::any_ptr object) const override;
    virtual void setValueAsString(omnetpp::any_ptr object, const char *value) const override;
    virtual int getFieldCount() const override;
    virtual const char *getFieldName(int field) const override;
    virtual int findField(const char *fieldName) const override;
    virtual unsigned int getFieldTypeFlags(int field) const override;
    virtual const char *getFieldTypeString(int field) const override;
    virtual const char **getFieldPropertyNames(int field) const override;
    virtual const char *getFieldProperty(int field, const char *propertyName) const override;
    virtual int getFieldArraySize(omnetpp::any_ptr object, int field) const override;
    virtual void setFieldArraySize(omnetpp::any_ptr object, int field, int size) const override;

    virtual const char *getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const override;
    virtual std::string getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const override;
    virtual omnetpp::cValue getFieldValue(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const override;

    virtual const char *getFieldStructName(int field) const override;
    virtual omnetpp::any_ptr getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const override;
};

Register_ClassDescriptor(MacFrameDescriptor)

MacFrameDescriptor::MacFrameDescriptor() : omnetpp::cClassDescriptor(omnetpp::opp_typename(typeid(csmacd_aloha::MacFrame)), "omnetpp::cPacket")
{
    propertyNames = nullptr;
}

MacFrameDescriptor::~MacFrameDescriptor()
{
    delete[] propertyNames;
}

bool MacFrameDescriptor::doesSupport(omnetpp::cObject *obj) const
{
    return dynamic_cast<MacFrame *>(obj)!=nullptr;
}

const char **MacFrameDescriptor::getPropertyNames() const
{
    if (!propertyNames) {
        static const char *names[] = {  nullptr };
        omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
        const char **baseNames = base ? base->getPropertyNames() : nullptr;
        propertyNames = mergeLists(baseNames, names);
    }
    return propertyNames;
}

const char *MacFrameDescriptor::getProperty(const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? base->getProperty(propertyName) : nullptr;
}

std::string MacFrameDescriptor::getValueAsString(omnetpp::any_ptr object) const
{
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    return ((cObject*)pp)->str();
}

void MacFrameDescriptor::setValueAsString(omnetpp::any_ptr object, const char *value) const
{
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    if (!fromStringIfExtractable(*pp, value))
        cClassDescriptor::setValueAsString(object, value);
}

int MacFrameDescriptor::getFieldCount() const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? 4+base->getFieldCount() : 4;
}

unsigned int MacFrameDescriptor::getFieldTypeFlags(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeFlags(field);
        field -= base->getFieldCount();
    }
    static unsigned int fieldTypeFlags[] = {
        FD_ISEDITABLE,    // FIELD_signalType
        FD_ISEDITABLE,    // FIELD_srcId
        FD_ISEDITABLE,    // FIELD_txId
        FD_ISEDITABLE,    // FIELD_frameDuration
    };
    return (field >= 0 && field < 4) ? fieldTypeFlags[field] : 0;
}

const char *MacFrameDescriptor::getFieldName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldName(field);
        field -= base->getFieldCount();
    }
    static const char *fieldNames[] = {
        "signalType",
        "srcId",
        "txId",
        "frameDuration",
    };
    return (field >= 0 && field < 4) ? fieldNames[field] : nullptr;
}

int MacFrameDescriptor::findField(const char *fieldName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    int baseIndex = base ? base->getFieldCount() : 0;
    if (strcmp(fieldName, "signalType") == 0) return baseIndex + 0;
    if (strcmp(fieldName, "srcId") == 0) return baseIndex + 1;
    if (strcmp(fieldName, "txId") == 0) return baseIndex + 2;
    if (strcmp(fieldName, "frameDuration") == 0) return baseIndex + 3;
    return base ? base->findField(fieldName) : -1;
}

const char *MacFrameDescriptor::getFieldTypeString(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeString(field);
        field -= base->getFieldCount();
    }
    static const char *fieldTypeStrings[] = {
        "int",    // FIELD_signalType
        "int",    // FIELD_srcId
        "long",    // FIELD_txId
        "omnetpp::simtime_t",    // FIELD_frameDuration
    };
    return (field >= 0 && field < 4) ? fieldTypeStrings[field] : nullptr;
}

const char **MacFrameDescriptor::getFieldPropertyNames(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldPropertyNames(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        case FIELD_signalType: {
            static const char *names[] = { "enum", "enum",  nullptr };
            return names;
        }
        default: return nullptr;
    }
}

const char *MacFrameDescriptor::getFieldProperty(int field, const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldProperty(field, propertyName);
        field -= base->getFieldCount();
    }
    switch (field) {
        case FIELD_signalType:
            if (!strcmp(propertyName, "enum")) return "MacSignalType";
            if (!strcmp(propertyName, "enum")) return "csmacd_aloha::MacSignalType";
            return nullptr;
        default: return nullptr;
    }
}

int MacFrameDescriptor::getFieldArraySize(omnetpp::any_ptr object, int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldArraySize(object, field);
        field -= base->getFieldCount();
    }
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    switch (field) {
        default: return 0;
    }
}

void MacFrameDescriptor::setFieldArraySize(omnetpp::any_ptr object, int field, int size) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldArraySize(object, field, size);
            return;
        }
        field -= base->getFieldCount();
    }
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set array size of field %d of class 'MacFrame'", field);
    }
}

const char *MacFrameDescriptor::getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldDynamicTypeString(object,field,i);
        field -= base->getFieldCount();
    }
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    switch (field) {
        default: return nullptr;
    }
}

std::string MacFrameDescriptor::getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValueAsString(object,field,i);
        field -= base->getFieldCount();
    }
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    switch (field) {
        case FIELD_signalType: return enum2string(static_cast<int>(pp->getSignalType()), "csmacd_aloha::MacSignalType");
        case FIELD_srcId: return long2string(pp->getSrcId());
        case FIELD_txId: return long2string(pp->getTxId());
        case FIELD_frameDuration: return simtime2string(pp->getFrameDuration());
        default: return "";
    }
}

void MacFrameDescriptor::setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValueAsString(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    switch (field) {
        case FIELD_signalType: pp->setSignalType((csmacd_aloha::MacSignalType)string2enum(value, "csmacd_aloha::MacSignalType")); break;
        case FIELD_srcId: pp->setSrcId(string2long(value)); break;
        case FIELD_txId: pp->setTxId(string2long(value)); break;
        case FIELD_frameDuration: pp->setFrameDuration(string2simtime(value)); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'MacFrame'", field);
    }
}

omnetpp::cValue MacFrameDescriptor::getFieldValue(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValue(object,field,i);
        field -= base->getFieldCount();
    }
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    switch (field) {
        case FIELD_signalType: return pp->getSignalType();
        case FIELD_srcId: return pp->getSrcId();
        case FIELD_txId: return (omnetpp::intval_t)(pp->getTxId());
        case FIELD_frameDuration: return pp->getFrameDuration().dbl();
        default: throw omnetpp::cRuntimeError("Cannot return field %d of class 'MacFrame' as cValue -- field index out of range?", field);
    }
}

void MacFrameDescriptor::setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValue(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    switch (field) {
        case FIELD_signalType: pp->setSignalType((csmacd_aloha::MacSignalType)value.intValue()); break;
        case FIELD_srcId: pp->setSrcId(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_txId: pp->setTxId(omnetpp::checked_int_cast<long>(value.intValue())); break;
        case FIELD_frameDuration: pp->setFrameDuration(value.doubleValue()); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'MacFrame'", field);
    }
}

const char *MacFrameDescriptor::getFieldStructName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructName(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    };
}

omnetpp::any_ptr MacFrameDescriptor::getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructValuePointer(object, field, i);
        field -= base->getFieldCount();
    }
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    switch (field) {
        default: return omnetpp::any_ptr(nullptr);
    }
}

void MacFrameDescriptor::setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldStructValuePointer(object, field, i, ptr);
            return;
        }
        field -= base->getFieldCount();
    }
    MacFrame *pp = omnetpp::fromAnyPtr<MacFrame>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'MacFrame'", field);
    }
}

}  // namespace csmacd_aloha

namespace omnetpp {

}  // namespace omnetpp

